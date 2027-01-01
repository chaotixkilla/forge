#!/usr/bin/env python3
"""Run commands in one container for a benchmark session that has no access to Docker.

  container_box.py start --container <name> --workspace <dir> --mount <dir in container> [--tools a,b]
  container_box.py serve <queue dir>          (started by `start`, outside the session's sandbox)
  container_box.py run <queue dir> <command> [args]   (what the session's tools call)

A session that can reach Docker can read every image and volume on the machine, which may hold a
case's finished work. This gives it one container and nothing else. A case's setup starts the
container and calls `start`, which writes the tools into .venv/bin and leaves a server running. A
tool puts its request in a folder of the workspace's .git; the server, which is outside the sandbox,
runs it with `docker exec` in that container and writes the result back. The server ends when its
container is gone. `box <command>` runs any other command there.
"""
import json
import os
import signal
import stat
import subprocess
import sys
import threading
import time
import uuid


def write(path, data):
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def start(argv):
    a = dict(zip(argv[::2], argv[1::2]))
    ws = os.path.realpath(a["--workspace"])
    q = os.path.join(ws, ".git", "box")
    os.makedirs(q, exist_ok=True)
    write(os.path.join(q, "conf.json"), json.dumps({"container": a["--container"], "ws": ws, "mount": a["--mount"]}).encode())
    bin_dir = os.path.join(ws, ".venv", "bin")
    os.makedirs(bin_dir, exist_ok=True)
    me = os.path.join(q, "client.py")
    with open(os.path.realpath(__file__), "rb") as f:
        write(me, f.read())
    for t in a.get("--tools", "python,python3,pip,pytest").split(",") + ["box"]:
        cmd = "" if t == "box" else t + " "
        p = os.path.join(bin_dir, t)
        with open(p, "w") as f:
            f.write(f'#!/bin/bash\nexec /usr/bin/python3 "{me}" run "{q}" {cmd}"$@"\n')
        os.chmod(p, 0o755)
    subprocess.Popen([sys.executable, os.path.realpath(__file__), "serve", q], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def execute(q, conf, rid):
    base = os.path.join(q, rid)
    try:
        with open(base + ".req", "rb") as f:
            r = json.loads(f.read())
        cwd, ws = os.path.realpath(r["cwd"]), conf["ws"]
        inside = cwd == ws or cwd.startswith(ws + os.sep)
        wd = os.path.normpath(os.path.join(conf["mount"], os.path.relpath(cwd, ws))) if inside else cwd
        has_in = os.path.exists(base + ".in")
        cmd = ["docker", "exec"] + (["-i"] if has_in else []) + ["-w", wd]
        for k in ("PYTHONPATH", "PYTEST_ADDOPTS"):
            if r.get("env", {}).get(k):
                cmd += ["-e", f"{k}={r['env'][k]}"]
        with open(base + ".out", "wb") as out, open(base + ".err", "wb") as err, \
                open(base + ".in" if has_in else os.devnull, "rb") as inp:
            code = subprocess.run(cmd + [conf["container"], *map(str, r["argv"])], stdin=inp, stdout=out, stderr=err).returncode
    except Exception as e:
        write(base + ".err", f"box: {e}\n".encode())
        code = 125
    write(base + ".exit", str(code).encode())


def serve(q):
    with open(os.path.join(q, "conf.json")) as f:
        conf = json.load(f)
    seen, checked = set(), 0.0
    while True:
        if time.time() - checked > 10:
            checked = time.time()
            r = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", conf["container"]], capture_output=True, text=True)
            if r.stdout.strip() != "true":
                return
        try:
            names = os.listdir(q)
        except OSError:
            return
        for n in names:
            if n.endswith(".req") and n not in seen:
                seen.add(n)
                threading.Thread(target=execute, args=(q, conf, n[:-4]), daemon=True).start()
        time.sleep(0.05)


def run(q, argv):
    base = os.path.join(q, uuid.uuid4().hex)
    mode = os.fstat(0).st_mode if not os.isatty(0) else 0
    if stat.S_ISREG(mode) or stat.S_ISFIFO(mode):
        write(base + ".in", sys.stdin.buffer.read())
    env = {k: os.environ[k] for k in ("PYTHONPATH", "PYTEST_ADDOPTS") if k in os.environ}
    write(base + ".req", json.dumps({"argv": argv, "cwd": os.getcwd(), "env": env}).encode())
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    at = {".out": 0, ".err": 0}

    def drain():
        for ext, to in ((".out", sys.stdout.buffer), (".err", sys.stderr.buffer)):
            if os.path.exists(base + ext):
                with open(base + ext, "rb") as f:
                    f.seek(at[ext])
                    d = f.read()
                at[ext] += len(d)
                to.write(d)
                to.flush()
    while not os.path.exists(base + ".exit"):
        drain()
        time.sleep(0.05)
    drain()
    with open(base + ".exit") as f:
        return int(f.read() or 1)


if __name__ == "__main__":
    what, rest = sys.argv[1], sys.argv[2:]
    sys.exit(start(rest) if what == "start" else serve(rest[0]) if what == "serve" else run(rest[0], rest[1:]))
