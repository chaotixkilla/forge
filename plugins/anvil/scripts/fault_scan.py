#!/usr/bin/env python3
"""Find environment faults in saved benchmark runs: what went wrong around the model, not in its work.

  python3 fault_scan.py <run dir>... [--detail] [--json out.json]

A run directory is what anvil's outcome_arms.py writes: result.json and
runs/<case>/<arm>-<i>/stream.jsonl. Each saved session's tool results (never the model's own
text) and the runner's record are read for these faults:

  signing      a commit refused because the host's git config asks for signing the sandbox blocks
  denied       a tool call the permission system or a deny rule refused
  denied-write a file write the runner means to allow (workspace, git directory, the session's
               project folder) refused
  hook         a tool call a plugin's own hook refused (the plugin's behavior, not the environment's)
  stop-hook    a plugin's Stop hook kept the session from ending, with what it asked (the plugin's
               behavior: its enforcement caught a step the run skipped)
  plugin-crash a traceback from one of the plugin's own scripts (under the run's stage/ folder or an
               installed plugin): a defect in the plugin, whether or not the session recovered
  sandbox      an operation the sandbox refused (writes outside the workspace, sockets)
  no-tool      a command or interpreter that isn't there (command not found, no such interpreter)
  no-module    an import that fails for a missing package
  network      a lookup or connection that fails for want of network
  docker       the container a case runs in unreachable or gone
  cap          the session ended on its turn or time limit
  runner       the runner's own fault: setup failed, no result, a stream with no result event

Each run is listed with the faults found and, with --detail, one line of evidence per fault.
A fault is evidence to read, not a verdict: `no-tool` for a linter the session tried and did
without is harmless, while `signing` on a plugin whose act stops when a commit fails changes
what the run measured. The summary counts runs per arm with each fault, per run directory.

outcome_arms.py calls scan_run on every run and void_reason on its faults: a run with a fault
that changes what it measured (VOIDING, or a refusal of a write the runner means to allow: the
workspace, its git directory, the session's own project folder) is recorded as faulted and left
out of every score.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

PATTERNS = {
    "signing": re.compile(r"gpg failed|failed to sign|error: gpg|signing failed|gpg: signing|cannot run gpg|ssh-keygen.*sign", re.I),
    "sandbox": re.compile(r"operation not permitted|sandbox(?:ed)? (?:denied|blocked|prevent)|read-only file system", re.I),
    "no-tool": re.compile(r"command not found|no such file or directory: \S*(?:python|pytest|pip|node|npm|cargo|go)\b|No such file or directory.*\.venv/bin", re.I),
    "no-module": re.compile(r"ModuleNotFoundError: No module named|ImportError: No module named", re.I),
    "network": re.compile(r"could not resolve host|temporary failure in name resolution|name or service not known|network is unreachable|connection refused.*(?:pypi|github|registry)", re.I),
    # At the start of a line, behind at most a few "docker:" or "Error response from daemon:" prefixes:
    # a page that quotes the message, which sessions read, is not the fault.
    "docker": re.compile(r"^[ \t]*(?:[\w./ \[\]-]{1,60}: ){0,4}(?:cannot connect to the docker daemon|no such container|container \S+ is not running)", re.I | re.M),
    "denied": re.compile(r"permission to use \S+ has been denied|was denied by|denied by the (?:user|permission)|blocked by (?:a )?(?:deny|permission) rule|requires approval", re.I),
}


def tool_results(events):
    """(text, is_error) of every tool result in the stream."""
    for e in events:
        if e.get("type") != "user":
            continue
        content = (e.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for c in content:
            if c.get("type") != "tool_result":
                continue
            body = c.get("content")
            if isinstance(body, list):
                body = "\n".join(x.get("text", "") for x in body if isinstance(x, dict))
            yield str(body or ""), bool(c.get("is_error"))


def result_texts(events):
    """(tool_use_id, text) of every tool result in the stream."""
    for e in events:
        if e.get("type") != "user":
            continue
        for c in (e.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_result":
                body = c.get("content")
                if isinstance(body, list):
                    body = "\n".join(x.get("text", "") for x in body if isinstance(x, dict))
                yield c.get("tool_use_id"), str(body or "")


# Faults that change what a run measured whatever the case: the run is voided.
VOIDING = ("signing", "docker", "runner", "denied-write", "hook-broken")
# A refusal of a write the runner means to allow (the workspace and its git directory) voids
# the run too. The session's own project folder, where its memory lives, is meant writable
# through the file tools, which the write guard admits and a refusal of voids as denied-write;
# the host's sandbox refuses Bash writes under ~/.claude whatever the settings allow, as it
# would for any sandboxed user, so a Bash refusal there is recorded, not voided.
MEANT_WRITABLE = re.compile(r"/ws/|/ws\b|\.git/|\.claude/projects/", re.I)
SANDBOX_WRITABLE = re.compile(r"/ws/|/ws\b|\.git/", re.I)
# The host's sandbox also keeps a repository's own config and hooks read-only whatever the
# settings allow (seen when `git push -u` records an upstream), so those refusals are recorded,
# not voided: every arm meets them, and the work itself (the push) goes through.
HOST_PROTECTED = re.compile(r"\.git/(?:config|hooks)\b")
# A traceback frame in a plugin's own script: the staged copy a benchmark runs, or an installed plugin.
PLUGIN_TRACE = re.compile(r'Traceback \(most recent call last\):.*?File "[^"]*(?:/stage/[^"/]+/[^"/]+/|/\.claude/plugins/)[^"]*"', re.S)
# The refused path follows the message (Python) or comes before it (find, mkdir, git).
REFUSED_PATH = re.compile(r"operation not permitted: (\S+?)(?:\\n|\s|$)")
REFUSED_BEFORE = re.compile(r"(\S+): operation not permitted(?!:)", re.I)


def void_reason(faults):
    """Why a run's faults void it, or None."""
    for k in VOIDING:
        if k in faults:
            return f"{k}: {faults[k][:160]}"
    if "sandbox" in faults:
        said = faults["sandbox"]
        paths = REFUSED_PATH.findall(said) + REFUSED_BEFORE.findall(said) or [said]
        if any(SANDBOX_WRITABLE.search(x) and "/.claude/" not in x and not HOST_PROTECTED.search(x) for x in paths):
            return f"sandbox: {faults['sandbox'][:160]}"
    return None


def scan_events(events, rec=None):
    """The faults of one session's events and the runner's record of it."""
    rec = rec or {}
    faults = {}
    if rec.get("error") and not str(rec["error"]).startswith("environment fault"):
        faults["runner"] = str(rec["error"])[:160]
    results = [e for e in events if e.get("type") == "result"]
    if not results:
        faults.setdefault("runner", "stream has no result event")
    else:
        last = results[-1]
        if last.get("subtype") in ("error_max_turns", "error_during_execution") or "max_turns" in str(last.get("subtype")):
            faults["cap"] = str(last.get("subtype"))
        texts = dict(result_texts(events))
        for d in last.get("permission_denials") or []:
            text = texts.get(d.get("tool_use_id"), "")
            kind = "hook" if re.search(r"hook error|hook blocked|blocked by .*hook", text, re.I) else "denied"
            # A hook that cannot even start (its interpreter or script not found) blocks every
            # call it matches without its own rule ever running: the environment's fault.
            if kind == "hook" and re.search(r"can't open file|No such file or directory|command not found", text, re.I):
                kind = "hook-broken"
            path = str((d.get("tool_input") or {}).get("file_path") or (d.get("tool_input") or {}).get("notebook_path") or "")
            if kind == "denied" and d.get("tool_name") in ("Edit", "Write", "NotebookEdit") and MEANT_WRITABLE.search(path):
                kind = "denied-write"
            faults.setdefault(kind, json.dumps(d)[:300])
    for e in events:
        if e.get("type") == "user":
            for c in (e.get("message") or {}).get("content") or []:
                t = c.get("text", "") if isinstance(c, dict) else ""
                if t.startswith("Stop hook feedback:"):
                    faults.setdefault("stop-hook", " ".join(t.split())[20:300])
    for text, _ in tool_results(events):
        m = PLUGIN_TRACE.search(text)
        if m and "plugin-crash" not in faults:
            faults["plugin-crash"] = " ".join(text[m.start():m.end() + 300].split())[:300]
        for name, pat in PATTERNS.items():
            if name in faults:
                continue
            m = pat.search(text)
            if m:
                a = max(0, m.start() - 60)
                faults[name] = " ".join(text[a:m.end() + 80].split())[:300]
    return faults


def scan_run(rdir, rec):
    stream = rdir / "stream.jsonl"
    if not stream.exists():
        return {"runner": str(rec.get("error") or "no stream saved")[:160]}
    events = []
    for line in stream.read_text(errors="replace").splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    faults = scan_events(events, rec)
    if rec.get("error") and re.search(r"timeout|timed out|over \d+s", str(rec["error"]), re.I):
        faults["cap"] = str(rec["error"])[:160]
    return faults


def runs_of(out):
    """(case, arm, index, run dir, record) for every saved run under a run directory."""
    recs = {}
    rj = out / "result.json"
    if rj.exists():
        try:
            for c in json.loads(rj.read_text()).get("cases", []):
                for arm, rs in (c.get("arms") or {}).items():
                    for r in rs:
                        if r.get("run"):
                            recs[(out / r["run"]).resolve()] = r
        except ValueError:
            pass
    for rdir in sorted((out / "runs").glob("*/*")):
        if not rdir.is_dir():
            continue
        m = re.match(r"(.+)-(\d+)$", rdir.name)
        arm = m.group(1) if m else rdir.name
        yield rdir.parent.name, arm, rdir, recs.get(rdir.resolve(), {})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--detail", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    report = []
    for d in map(Path, a.dirs):
        per_arm = defaultdict(Counter)
        total = Counter()
        rows = []
        for case, arm, rdir, rec in runs_of(d):
            f = scan_run(rdir, rec)
            total[arm] += 1
            per_arm[arm].update(f.keys())
            if f:
                per_arm[arm]["any"] += 1
            rows.append({"case": case, "arm": arm, "run": str(rdir), "faults": f, "score": rec.get("score")})
        report.append({"dir": str(d), "runs": rows})
        if not total:
            continue
        print(f"\n{d}")
        for arm in sorted(total):
            c = per_arm[arm]
            parts = ", ".join(f"{k} {v}" for k, v in sorted(c.items()) if k != "any")
            print(f"  {arm:<22} {c['any']:>3}/{total[arm]:<3} runs with a fault   {parts}")
        if a.detail:
            for r in rows:
                for k, v in r["faults"].items():
                    print(f"    {r['case']}/{Path(r['run']).name} {k}: {v}")
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    sys.exit(main())
