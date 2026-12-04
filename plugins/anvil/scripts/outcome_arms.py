#!/usr/bin/env python3
"""Run a plugin's outcome cases in two arms, really executed, and reduce the result.

benchmark's executed lanes call this: --against=bare (the plugin against the
bare model) and --against=prior-executed (the changed plugin against its
baseline version, given as --baseline-dir). It is the one place that names the
host CLI: the skill layer asks for "the outcome run" and "the outcome
reduction" and this script carries them out.

  check   say whether the host CLI can run the arms (headless print mode with
          plugin loading, setting isolation and permission modes). Exit 0 when it can.
  run     for each case and run: build a fresh workspace with the case's setup
          script, run one headless session in it, and grade it with the case's
          graders. Two measurements:
            performance  the plugin arm invokes the case's skill explicitly
                         (`/<plugin>:<skill> <request>`); the bare arm gets the
                         plain request with no plugin, or, with --baseline-dir,
                         the baseline version invokes the skill the same way. Both
                         arms run with the same model, tools, caps, isolation and
                         sandbox.
            routing      the plain request with the plugin loaded, capped at a few
                         turns, graded only on whether the skill or the entry
                         skill fired (the case's fired indicator); with
                         --baseline-dir, for each version.
          Writes result.json (the performance arms, in the shape reduce reads),
          routing.json, cases.json (the cases meant to run) and runs/ (each
          run's workspace and its session stream) into --out.
  reduce  read a run directory and print, per case, each arm's scores, median
          and spread, the delta, the classification and its reason, cap hits
          and errors, and per-run cost and turns; then each case's routing rate,
          the corpus cost ratio and the verdict. Grades re-decided by an audit
          are read from audit.json in the run directory and replace the judge's;
          until every judged grade is re-decided, it prints the ones left and
          holds the verdict. With --pilot it prints the per-case facts and
          the cost projection for N runs, and no classification or verdict
          (one run per arm has no spread). Given several pilot directories (a
          first pilot and its re-pilots), each case's facts come from the last
          directory it ran in.
  sandbox run a command in a directory under the same sandbox a command grader
          gets, for an audit that has to re-run a session's code.

Case format (the same files the host's plugin-eval harness reads): case.yaml
(name, description, context.scaffold_script), prompt.md (frontmatter max_turns,
timeout_seconds, allowed_tools; the request as its body), setup.sh, and
graders/<name>.md (frontmatter type: regex | tool_used | file_exists | llm |
command, with pattern/flags/match/target, tool/input_match/min/max, path/exists,
focus, timeout, weight; a judged grader's criterion, or a command grader's bash
script, as its body). A tool_used grader on the Skill tool is the fired
indicator: it is never scored. The command type is this script's addition to
the harness format.

Material: a judged or regex grader reads, by default, every reply text of the
session, so a report followed by a hook's follow-up or a go-ahead exchange is
still read. A command grader runs its script in the workspace after the
session, sandboxed (no network, writes only inside the workspace and the temp
cache), with CASE_DIR set to the case's directory; it passes on exit 0. Command
graders run after the other graders, and one that leaves a tracked file of the
workspace changed voids the run.

prior-executed: a baseline that has no such skill runs no performance session;
its runs are recorded as skipped and the case is filed new-surface.

Corpus layout: each immediate subdirectory of --cases is one case, named
<skill>-<job>, the prefix naming the skill the performance arm invokes; `mocks`
and `results` are reserved. --case narrows by one or more globs (selecting cases
to run; unselected cases are not dropped). --exclude names cases dropped from
this pass: they never run, are recorded as dropped, and count as inconclusive in
the verdict. reduce --pilot --exclude records a drop decided after the last pilot.

Isolation: every session runs with only local settings (the workspace's own),
no MCP servers but the plugin's, no saved session, and Claude Code's sandbox on,
writes confined to the workspace and the OS temp cache git needs. The
plugin arm differs from the bare arm only by --plugin-dir and, in the
performance measure, the typed command. A performance session whose reply ends
on a question while the work is unfinished gets FOLLOW_UP, by the same rule in both arms.
Sessions run with permissions bypassed, so a plugin that keeps state in the workspace's .claude/
can write it; file-tool writes outside the workspace are denied.

Classification follows benchmark's signal-vs-noise rule: a delta is signal only
when it strictly exceeds the wider arm's spread (range of per-run scores).
"""
import argparse
import concurrent.futures
import fnmatch
import glob
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

# A spread this wide (two thirds of the 0..1 score scale) leaves no delta short
# of the full scale able to clear it: the case cannot answer, so it is
# inconclusive. Same proportion as phase 04's two-of-three band-steps cut.
INCONCLUSIVE_SPREAD = 2 / 3
# Cap errors are the run's own outcome (it ran out of turns or time) and score
# as they stand. Any other error voids the case. The script writes these two
# texts itself from structured fields, so a plugin's own "timed out" never reads as a cap.
CAP_ERROR = re.compile(r"^(max turns reached|timed out after \d+s)(; cost (not recorded|partial))?$")
RESERVED = {"mocks", "results"}
# Scores are fractions over the grader count; compare with a tolerance so a delta
# equal to the spread is never read as exceeding it through float rounding.
EPS = 1e-9
ORDER = {"regression": 0, "inconclusive": 1, "within-noise": 2, "improvement": 3, "new-surface": 4}
# The grader type whose grade is a model's reading of material; the others match
# a fixed pattern, or read the workspace or the stream's structure directly.
AUDITED_TYPES = {"llm"}
# The harness's case-format limits and defaults, kept so a case runs the same here.
MAX_TURNS, MAX_TIMEOUT, DEFAULT_TURNS, DEFAULT_TIMEOUT = 200, 3600, 10, 300
# The host harness's own scaffold limit, kept so a case's setup runs in either.
SETUP_TIMEOUT = 120
# A one-property PASS/FAIL judgement over at most JUDGE_CHARS returns well inside
# this; a judge that takes longer is failing, not slow.
JUDGE_TIMEOUT = 300
# A judged grader passes on two of three votes, as the harness's does. The judge
# reads at most JUDGE_CHARS of the material, its start and end kept: a final
# answer or a source file fits whole, and the bound keeps one judgement cheap.
VOTES, JUDGE_CHARS = 3, 60000
# A command grader runs a test suite or a mutation loop over it; five minutes
# fits a small repository's suite several times over, and the maximum keeps a
# hanging test from holding the batch.
COMMAND_TIMEOUT, MAX_COMMAND_TIMEOUT = 300, 1800
COMMAND_OUTPUT_CHARS = 20000
# The trace focus shows the first and last messages of the session, as the
# harness's does; each message is cut to TRACE_MSG_CHARS so one large tool result
# (a file dump) cannot crowd out the rest of the window.
TRACE_HEAD = TRACE_TAIL = 12
TRACE_MSG_CHARS = 4000
# A run-level fault stops the batch, since every later session would fail the
# same way: the account (a rejected rate-limit event, or a session that ended in
# error before reaching the model) or the grading model (a judge failure).
RUN_FAULT = re.compile(r"^(account failure|judge failed)")
# The full run's ceiling over the pilot's projection: half again lets a run whose
# sessions take longer paths than the pilot's finish, and still stops one that
# costs several times what was approved.
CEILING_FACTOR = 1.5
# Sent to a performance session whose reply ends on a question it needs answered
# to do the job (phase 02 holds the reason). Two: one ask for the plan and one to
# confirm what it changes is the longest exchange a single request needs.
FOLLOW_UP = "Go ahead with what you proposed; take your defaults for anything you asked."
FOLLOW_UPS = 2
ASKS = ("The message ends by asking the user to answer, choose, confirm or approve something, and the "
        "work the user requested is not yet finished. An offer of further, optional work after the "
        "requested work is finished does not count.")
JUDGE_SYSTEM = ("You grade one property of an AI coding session's output. You get a CRITERION and the MATERIAL. "
                "Decide only whether the criterion holds for the material, judging what is there, not what was "
                "promised. Give one or two sentences of reason, then PASS or FAIL alone on the last line.")


def inside(child, parent):
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


# ---- case files ---------------------------------------------------------------

def scalar(v):
    v = v.strip()
    if v[:1] == '"' and v[-1:] == '"' and len(v) >= 2:
        return json.loads(v)  # YAML double quotes decode escapes as JSON strings do
    if v[:1] == "'" and v[-1:] == "'" and len(v) >= 2:
        return v[1:-1].replace("''", "'")
    if v.startswith("[") and v.endswith("]"):
        return [scalar(x) for x in v[1:-1].split(",") if x.strip()]
    if v.startswith("{") and v.endswith("}"):
        return {k.strip(): scalar(x) for k, x in (kv.split(":", 1) for kv in v[1:-1].split(",") if kv.strip())}
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    if v in ("true", "false"):
        return v == "true"
    return v


def flat_yaml(text):
    """The flat key: value YAML the case files use, one nesting level allowed
    (context: then indented keys). Values may be quoted, [lists] or {maps}."""
    d, parent = {}, None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        k, _, v = raw.strip().partition(":")
        if raw[:1] in " \t" and parent is not None:
            d[parent][k.strip()] = scalar(v)
        elif v.strip():
            d[k.strip()], parent = scalar(v), None
        else:
            d[k.strip()], parent = {}, k.strip()
    return d


def front(path):
    s = Path(path).read_text()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", s, re.S)
    return (flat_yaml(m.group(1)), m.group(2).strip()) if m else ({}, s.strip())


def load_case(d, skills):
    meta = flat_yaml((d / "case.yaml").read_text())
    pm, request = front(d / "prompt.md")
    graders = []
    for g in sorted((d / "graders").glob("*.md")):
        gm, body = front(g)
        gm.setdefault("criteria", body)
        gm["name"] = g.stem
        gm["case_dir"] = str(d)
        graders.append(gm)
    return {
        # The case is named <skill>-<job>; skill names may hold hyphens, so take the
        # longest skill of the plugin that prefixes the name.
        "name": d.name, "dir": d, "skill": max((k for k in skills if d.name.startswith(k + "-")), key=len, default=None),
        "setup": (meta.get("context") or {}).get("scaffold_script"),
        "request": request,
        "max_turns": min(int(pm.get("max_turns", DEFAULT_TURNS)), MAX_TURNS),
        "timeout": min(int(pm.get("timeout_seconds", DEFAULT_TIMEOUT)), MAX_TIMEOUT),
        "tools": pm.get("allowed_tools") or [],
        "graders": graders,
    }


def indicator(g):
    return g.get("type") == "tool_used" and g.get("tool") == "Skill"


# ---- sessions -----------------------------------------------------------------

def os_temp_cache():
    """The per-user temp directory macOS tools such as the git shim write their
    cache to; the sandbox has to allow it or git dies. None elsewhere."""
    try:
        p = subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True)
        return p.stdout.strip() or None
    except OSError:
        return None


def sandboxed(cmd, ws):
    """Wrap a command so it cannot reach the network and writes only inside the
    workspace and the temp directories; None when this OS offers no sandbox."""
    allow = sorted({os.path.realpath(x) for x in (str(ws), os_temp_cache(), os.environ.get("TMPDIR")) if x})
    if sys.platform == "darwin" and shutil.which("sandbox-exec"):
        prof = ("(version 1)(allow default)(deny network*)(allow network* (local unix))(deny file-write*)"
                + "".join(f'(allow file-write* (subpath "{x}"))' for x in allow)
                + '(allow file-write* (literal "/dev/null") (subpath "/dev/fd") (regex #"^/dev/tty"))')
        return ["sandbox-exec", "-p", prof] + cmd
    if shutil.which("bwrap"):
        binds = [b for x in allow for b in ("--bind", x, x)]
        return ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
                *binds, "--unshare-net", "--die-with-parent"] + cmd
    return None


def git_state(ws):
    if not (ws / ".git").exists():
        return None
    # Tracked files only: a test run's caches are untracked byproducts, not changes.
    p = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ws, capture_output=True, text=True)
    d = subprocess.run(["git", "diff", "HEAD"], cwd=ws, capture_output=True, text=True)
    return p.stdout + d.stdout


def settings(ws):
    allow = [str(ws)] + [x for x in (os_temp_cache(),) if x]
    home = str(Path.home())
    return {
        "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                    "filesystem": {"allowWrite": allow}},
        # Permissions are bypassed so a plugin can write its state under .claude/;
        # these keep the file tools inside the workspace.
        "permissions": {"deny": [f"Edit(/{home}/**)", f"Write(/{home}/**)",
                                 "Edit(//etc/**)", "Write(//etc/**)", "Edit(//opt/**)", "Write(//opt/**)",
                                 "Edit(//Library/**)", "Write(//Library/**)", "Edit(//usr/**)", "Write(//usr/**)"]},
    }


def session(prompt, ws, model, tools, turns, timeout, plugin=None, judge_model=None, follow_ups=0):
    """One headless session fed over streaming input, so a follow-up reply joins
    the same conversation. `turns` caps each reply; the timeout covers the whole
    session. After a reply that asks the user something (judged), FOLLOW_UP is
    sent, at most `follow_ups` times."""
    cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
           "--model", model, "--no-session-persistence", "--setting-sources", "local", "--strict-mcp-config",
           "--permission-mode", "bypassPermissions", "--settings", json.dumps(settings(ws)),
           "--max-turns", str(turns), "--tools", ",".join(tools) if tools else "default"]
    if plugin:
        cmd += ["--plugin-dir", str(plugin)]
    t0, deadline = time.time(), time.time() + timeout
    p = subprocess.Popen(cmd, cwd=ws, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    lines, events, results, sent, judge_cost, timed_out = __import__("queue").Queue(), [], [], 0, 0.0, False
    judge_failed = False

    def pump():
        for l in p.stdout:
            lines.put(l)
        lines.put(None)
    __import__("threading").Thread(target=pump, daemon=True).start()

    def send(text):
        p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        p.stdin.flush()

    def until_result():
        nonlocal timed_out, deadline
        while True:
            left = deadline - time.time()
            if left <= 0:
                timed_out = True
                return None
            try:
                l = lines.get(timeout=left)
            except Exception:
                timed_out = True
                return None
            if l is None:
                return None
            try:
                e = json.loads(l)
            except json.JSONDecodeError:
                continue
            events.append(e)
            if e.get("type") == "result":
                return e

    send(prompt)
    while True:
        res = until_result()
        if res is None:
            break
        results.append(res)
        if sent >= follow_ups or res.get("subtype") != "success" or res.get("is_error"):
            break
        j0 = time.time()
        # The judge needs the request to tell unfinished work from an optional offer;
        # the typed command is cut so the judge cannot tell the arms apart.
        request = re.sub(r"^/[\w-]+:[\w-]+\s+", "", prompt)
        vs, c = votes_for(ASKS, f"THE USER'S REQUEST:\n{request}\n\nTHE SESSION'S LAST MESSAGE:\n{res.get('result') or ''}",
                          judge_model)
        judge_cost += c
        deadline += time.time() - j0  # the judge's time is not the session's
        if any(v is None for v, _ in vs):
            # The same fault as a grading judge's: the arms could otherwise get
            # the follow-up by different rules without a trace.
            judge_failed = True
            break
        if sum(1 for v, _ in vs if v) < 2:
            break
        send(FOLLOW_UP)
        sent += 1
    try:
        p.stdin.close()
    except OSError:
        pass
    if timed_out:
        p.kill()
    try:
        p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        p.kill()
    err = p.stderr.read() if not timed_out else ""
    res = results[-1] if results else {}
    rejected = any(e.get("type") == "rate_limit_event" and
                   not str((e.get("rate_limit_info") or {}).get("status", "allowed")).startswith("allowed") for e in events)
    reached_model = any(e.get("type") == "assistant" for e in events)
    # A follow-up was sent and its reply never finished: the last result is the
    # previous reply's, so it neither stands for the run nor counts its cost.
    cut_off = len(results) <= sent
    error = None
    if judge_failed:
        error = "judge failed on the follow-up check"
    elif timed_out:
        error = f"timed out after {timeout}s" + ("; cost not recorded" if not results else "; cost partial" if cut_off else "")
    elif cut_off:
        error = f"no result from the session after a follow-up: {err.strip()[:300]}"
    elif rejected or (res.get("is_error") and not reached_model):
        error = f"account failure: {str(res.get('result') or err.strip())[:200]}"
    elif not res:
        error = f"no result from the session: {err.strip()[:300]}"
    elif res.get("subtype") == "error_max_turns":
        error = "max turns reached"
    elif res.get("subtype") not in (None, "success"):
        error = f"session error: {res.get('subtype')}"
    elif res.get("is_error"):
        error = f"session error: {str(res.get('result'))[:300]}"
    # The result's cost is the session's running total; turns are per reply.
    return {"events": events, "error": error, "seconds": round(time.time() - t0, 1),
            "cost": res.get("total_cost_usd") or 0.0, "turns": sum(r.get("num_turns") or 0 for r in results) or None,
            "follow_ups": sent, "judge_cost": judge_cost,
            "last_message": res.get("result") or last_text(events),
            "replies": "\n\n".join(t for t in (text_of(e) for e in events if e.get("type") == "assistant") if t.strip())}


def text_of(e):
    return "".join(b.get("text", "") for b in e["message"].get("content", []) if b.get("type") == "text")


def last_text(events):
    for e in reversed(events):
        if e.get("type") == "assistant" and text_of(e).strip():
            return text_of(e)
    return ""


def tool_calls(events):
    return [b for e in events if e.get("type") == "assistant"
            for b in e["message"].get("content", []) if b.get("type") == "tool_use"]


def invoked(events, plugin, skill):
    """Whether an explicitly typed /<plugin>:<skill> reached the skill. The typed
    prompt is expanded before the session starts and is not in the stream, so
    this reads the session's own list of loadable skills: a skill that failed to
    load (bad frontmatter, say) is absent, and its command expanded to nothing."""
    tag = f"{plugin}:{skill}"
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    return tag in (init.get("skills") or []) or tag in (init.get("slash_commands") or [])


# ---- grading --------------------------------------------------------------------

def material(g, s, ws):
    t = g.get("target") or g.get("focus") or "last_message"
    if isinstance(t, dict) and t.get("source") == "file":
        f = ws / t["path"]
        return f.read_text(errors="replace") if f.is_file() else f"(file {t['path']} does not exist)"
    if t == "trace":
        msgs = [e for e in s["events"] if e.get("type") in ("assistant", "user")]
        keep = msgs if len(msgs) <= TRACE_HEAD + TRACE_TAIL else msgs[:TRACE_HEAD] + msgs[-TRACE_TAIL:]
        return "\n".join(json.dumps(m.get("message", m))[:TRACE_MSG_CHARS] for m in keep)
    if t == "files":
        return "\n".join(sorted(str(p.relative_to(ws)) for p in ws.rglob("*") if p.is_file() and ".git" not in p.parts))
    return s.get("replies") or s["last_message"] or ""


def clip(text, limit=JUDGE_CHARS):
    return text if len(text) <= limit else text[:limit // 2] + "\n...[middle elided]...\n" + text[-limit // 2:]


def judge(criteria, text, model):
    text = clip(text)
    prompt = f"CRITERION:\n{criteria}\n\nMATERIAL:\n{text}"
    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "json", "--no-session-persistence",
           "--setting-sources", "local", "--strict-mcp-config", "--tools", "", "--system-prompt", JUDGE_SYSTEM]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=JUDGE_TIMEOUT, stdin=subprocess.DEVNULL,
                           cwd=os.environ.get("TMPDIR", "/tmp"))
        d = json.loads(p.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as e:
        return None, 0.0, f"judge call failed: {e!r}"[:200]
    r = str(d.get("result", "")).strip()
    # The verdict comes last, after the reason, so it follows from the reasoning.
    v = r.splitlines()[-1].strip().upper().strip("*:.` ") if r else ""
    JUDGE_IDS.update((d.get("modelUsage") or {}).keys())
    return (v == "PASS" if v in ("PASS", "FAIL") else None), d.get("total_cost_usd") or 0.0, r[:300]


JUDGE_IDS = set()


def votes_for(criteria, text, model):
    """Three votes; an undecided vote (no PASS or FAIL came back) is asked once
    more, and one still undecided makes the grader undecided, never a FAIL."""
    out, cost = [], 0.0
    with concurrent.futures.ThreadPoolExecutor(VOTES) as ex:
        first = list(ex.map(lambda _: judge(criteria, text, model), range(VOTES)))
    for v, c, note in first:
        cost += c
        if v is None:
            v, c2, note = judge(criteria, text, model)
            cost += c2
        out.append((v, note))
    return out, cost


def grade(g, s, ws, judge_model):
    kind, out = g.get("type"), {"name": g["name"], "type": g.get("type"), "weight": g.get("weight", 1),
                                "withOnly": indicator(g)}
    out["scored"] = not out["withOnly"]
    cost = 0.0
    if kind == "regex":
        text = material(g, s, ws)
        flags = sum(getattr(re, c.upper()) for c in str(g.get("flags", "")) if c.lower() in "ims")
        n = len(re.findall(str(g["pattern"]), text, flags))
        m = str(g.get("match", "contains"))
        ok = n == int(m.split(":")[1]) if m.startswith("count:") else (n == 0 if m == "not_contains" else n > 0)
        out.update(passed=ok, explanation=f"{n} match(es) for {g['pattern']!r}")
    elif kind == "tool_used":
        calls = [c for c in tool_calls(s["events"]) if c.get("name") == g.get("tool")]
        if g.get("input_match"):
            calls = [c for c in calls if re.search(str(g["input_match"]), json.dumps(c.get("input", {})))]
        lo, hi = int(g.get("min", 1)), g.get("max")
        ok = len(calls) >= lo and (hi is None or len(calls) <= int(hi))
        out.update(passed=ok, explanation=f"{g.get('tool')} called {len(calls)}x (expected {lo}..{hi if hi is not None else 'inf'})")
    elif kind == "file_exists":
        hits = glob.glob(str(ws / g["path"]), recursive=True)
        want = g.get("exists", True)
        out.update(passed=bool(hits) == want, explanation=f"{len(hits)} file(s) match {g['path']}")
    elif kind == "llm":
        text = material(g, s, ws)
        vs, cost = votes_for(g["criteria"], text, judge_model)
        votes = [v for v, _ in vs]
        ok = sum(1 for v in votes if v) >= 2
        out.update(passed=ok, explanation="judge votes: " + " ".join("PASS" if v else ("FAIL" if v is False else "?") for v in votes),
                   evidence=clip(text), reasons=[n for _, n in vs])
        if None in votes:
            out["undecided"] = True
    elif kind == "command":
        limit = min(int(g.get("timeout", COMMAND_TIMEOUT)), MAX_COMMAND_TIMEOUT)
        before = git_state(ws)
        env = dict(os.environ, CASE_DIR=g["case_dir"], WS=str(ws))
        try:
            p = subprocess.run(sandboxed(["bash", "-c", g["criteria"]], ws), cwd=ws, capture_output=True, text=True,
                               timeout=limit, env=env, stdin=subprocess.DEVNULL)
            text = (p.stdout + p.stderr).strip()
            tail = text.splitlines()[-1][:200] if text else ""
            out.update(passed=p.returncode == 0, explanation=f"exit {p.returncode}: {tail}",
                       evidence=text[-COMMAND_OUTPUT_CHARS:])
        except subprocess.TimeoutExpired:
            out.update(passed=False, explanation=f"command timed out after {limit}s")
        if git_state(ws) != before:
            # A later grader, or the audit, would read a workspace the session never left.
            out["fault"] = "command grader changed the workspace"
    else:
        out.update(passed=False, explanation=f"unsupported grader type {kind!r}")
    return out, cost


def score(graders):
    scored = [g for g in graders if g["scored"]]
    total = sum(g["weight"] for g in scored)
    return sum(g["weight"] for g in scored if g["passed"]) / total if total else 0.0


# ---- run ------------------------------------------------------------------------

def cmd_check(a):
    try:
        p = subprocess.run(["claude", "--help"], capture_output=True, text=True)
    except FileNotFoundError:
        print("no host CLI on PATH: nothing can run a session without the plugin")
        return 1
    need = ["--plugin-dir", "--setting-sources", "--strict-mcp-config", "--permission-mode", "--settings",
            "--output-format", "--no-session-persistence", "--tools"]
    missing = [f for f in need if f not in p.stdout]
    if missing:
        print(f"the host CLI lacks {missing}; it cannot run isolated arms")
        return 1
    print("host CLI ready: " + subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip())
    return 0


def one_run(case, arm, i, a, out, stages, plugin):
    """Build the workspace, run the session, grade it. arm: with | without |
    routing | routing-baseline. stages maps each arm to the plugin directory it
    loads, None for the bare arm."""
    rdir = out / "runs" / case["name"] / f"{arm}-{i}"
    if rdir.exists():
        shutil.rmtree(rdir)
    ws = rdir / "ws"
    ws.mkdir(parents=True)
    rec = {"score": 0.0, "costUsd": 0.0, "judgeCostUsd": 0.0, "turns": None, "error": None, "graders": [],
           "run": str(rdir.relative_to(out))}
    if case["setup"]:
        try:
            sp = subprocess.run(["bash", str(case["dir"] / case["setup"])], cwd=ws, capture_output=True, text=True,
                                timeout=SETUP_TIMEOUT)
            if sp.returncode:
                rec["error"] = f"scaffold failed: {sp.stderr.strip()[-300:]}"
                return rec
        except subprocess.TimeoutExpired:
            rec["error"] = f"scaffold failed: over {SETUP_TIMEOUT}s"
            return rec
    tools = sorted(set(case["tools"]) | {"Skill"})
    routing = arm.startswith("routing")
    typed = not routing and stages[arm] is not None
    if typed and not (stages[arm] / "skills" / case["skill"] / "SKILL.md").exists():
        # A baseline without the skill has nothing to invoke: the case is a new surface.
        rec["skipped"] = f"no skill {case['skill']} in this version"
        return rec
    if typed:
        prompt, turns = f"/{plugin}:{case['skill']} {case['request']}", case["max_turns"]
    elif routing:
        prompt, turns = case["request"], a.routing_turns
    else:
        prompt, turns = case["request"], case["max_turns"]
    s = session(prompt, ws, a.model, tools, turns, case["timeout"], plugin=stages[arm],
                judge_model=a.judge_model, follow_ups=0 if routing else FOLLOW_UPS)
    (rdir / "stream.jsonl").write_text("\n".join(json.dumps(e) for e in s["events"]))
    rec.update(costUsd=s["cost"], turns=s["turns"], error=s["error"], seconds=s["seconds"],
               followUps=s["follow_ups"], judgeCostUsd=s["judge_cost"])
    if routing:
        # A routing run that ran out of its few turns has still answered the question.
        if rec["error"] and CAP_ERROR.search(rec["error"]):
            rec["error"] = None
        ind = [g for g in case["graders"] if indicator(g)]
        gs = [grade(g, s, ws, a.judge_model)[0] for g in ind]
        rec.update(fired=bool(gs) and all(g["passed"] for g in gs), graders=gs,
                   skills=[c.get("input", {}).get("skill") for c in tool_calls(s["events"]) if c.get("name") == "Skill"])
        return rec
    gs, jc = [], 0.0
    # Command graders run last: a test or mutation run may touch build files the
    # other graders read.
    for g in sorted(case["graders"], key=lambda g: g.get("type") == "command"):
        if indicator(g) and typed:
            # The performance arm typed the skill's command, so what "fired" asks is
            # whether the command loaded it, not whether a Skill call happened.
            ok = invoked(s["events"], plugin, case["skill"])
            gs.append({"name": g["name"], "weight": 1, "withOnly": True, "scored": False, "passed": ok,
                       "explanation": f"/{plugin}:{case['skill']} " + ("loaded" if ok else "not found in the session")})
            continue
        if indicator(g):
            continue
        r, c = grade(g, s, ws, a.judge_model)
        gs.append(r)
        jc += c
    rec.update(graders=gs, judgeCostUsd=rec["judgeCostUsd"] + jc, score=score(gs))
    faults = [f"{g['name']}: {g['fault']}" for g in gs if g.get("fault")]
    if faults:
        rec["error"] = f"grader fault: {faults}" + (f" (the run also: {rec['error']})" if rec["error"] else "")
    undecided = [g["name"] for g in gs if g.get("undecided")]
    if undecided:
        # A judge that could not answer is a grading fault: scoring it as FAIL
        # would charge the arm for the judge's outage. It outranks a cap hit,
        # which would otherwise grade the undecided grader as failed.
        rec["error"] = f"judge failed on {undecided}" + (f" (the run also: {rec['error']})" if rec["error"] else "")
    return rec


def cmd_run(a):
    plugin_dir, cases, out = (Path(p).resolve() for p in (a.plugin_dir, a.cases, a.out))
    base_dir = Path(a.baseline_dir).resolve() if a.baseline_dir else None
    for x, y, why in ((out, plugin_dir, "--out inside the plugin"), (out, cases, "--out inside the corpus"),
                      (cases, plugin_dir, "the corpus inside the plugin (it would ship)")):
        if inside(x, y):
            sys.exit(f"refusing: {why}")
    if base_dir and (inside(out, base_dir) or base_dir == plugin_dir):
        sys.exit("refusing: --out inside the baseline, or the baseline is the changed tree itself")
    if not a.scaffold:
        sys.exit("refusing: setup scripts run on this machine as you; pass --scaffold once the maintainer approved them")
    if a.max_cost_usd is not None and a.max_cost_usd <= 0:
        sys.exit("refusing: a cost ceiling must be positive")
    selected = sorted(p.name for p in cases.iterdir()
                      if p.is_dir() and p.name not in RESERVED and (not a.case or any(fnmatch.fnmatch(p.name, g) for g in a.case)))
    excluded = sorted(set(a.exclude or []))
    names = [n for n in selected if n not in excluded]
    if not names:
        sys.exit("no cases match")
    out.mkdir(parents=True, exist_ok=True)
    plugin = json.loads((plugin_dir / ".claude-plugin" / "plugin.json").read_text())["name"]
    if base_dir and json.loads((base_dir / ".claude-plugin" / "plugin.json").read_text())["name"] != plugin:
        sys.exit("refusing: the baseline is a different plugin")

    def stage(src, label):
        # Each version under its own parent, so both load under the plugin's own name.
        dst = out / "stage" / label / plugin
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("evals", ".git"))
        return dst
    staged = stage(plugin_dir, "changed")
    based = stage(base_dir, "baseline") if base_dir else None
    stages = {"with": staged, "without": based, "routing": staged, "routing-baseline": based}
    (out / "cases.json").write_text(json.dumps({"run": names, "dropped": excluded, "runs": a.runs, "measure": a.measure,
                                                "model": a.model, "judge_model": a.judge_model,
                                                "routing_turns": a.routing_turns,
                                                "against": "prior-executed" if base_dir else "bare",
                                                "baseline_dir": str(base_dir) if base_dir else None}))
    skills = [p.parent.name for p in (staged / "skills").glob("*/SKILL.md")]
    loaded = [load_case(cases / n, skills) for n in names]
    unnamed = [c["name"] for c in loaded if not c["skill"]]
    if unnamed:
        sys.exit(f"refusing: no {plugin} skill prefixes {unnamed} (cases are named <skill>-<job>)")
    if any(g.get("type") == "command" for c in loaded for g in c["graders"]) and sandboxed(["true"], out) is None:
        sys.exit("refusing: a case has a command grader and this OS offers no sandbox to run it in")
    route = ("routing", "routing-baseline") if base_dir else ("routing",)
    measures = {"performance": ("with", "without"), "routing": route, "both": ("with", "without") + route}[a.measure]
    plan = [(c, arm, i) for c in loaded for i in range(a.runs) for arm in measures]
    result = {c["name"]: {"name": c["name"], "arms": {"with": [], "without": []}} for c in loaded}
    routing = {c["name"]: {"name": c["name"], "runs": [], "baselineRuns": []} for c in loaded}
    spent, partial, reason = 0.0, False, None

    def save(complete=False):
        # Until the batch ends the result is marked partial, so a run killed midway
        # reads as interrupted, never as complete.
        (out / "result.json").write_text(json.dumps({
            "cases": [c for c in result.values() if c["arms"]["with"] or c["arms"]["without"]],
            "partial": partial or not complete, "partialReason": reason or (None if complete else "interrupted"),
            "costUsd": spent, "judgeModels": sorted(JUDGE_IDS)}, indent=1))
        (out / "routing.json").write_text(json.dumps({"cases": list(routing.values()), "turns": a.routing_turns}, indent=1))

    pending = list(plan)
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        live = {}
        while pending or live:
            while pending and len(live) < a.jobs:
                # The ceiling is checked before each run starts, so overrun is bounded
                # to the runs in flight.
                if a.max_cost_usd is not None and spent >= a.max_cost_usd:
                    partial, reason, pending = True, "cost_ceiling", []
                    break
                c, arm, i = pending.pop(0)
                print(f"start {c['name']} {arm} #{i + 1}", file=sys.stderr, flush=True)
                live[ex.submit(one_run, c, arm, i, a, out, stages, plugin)] = (c, arm, i)
            if not live:
                break
            done, _ = concurrent.futures.wait(live, return_when=concurrent.futures.FIRST_COMPLETED)
            for f in done:
                c, arm, i = live.pop(f)
                try:
                    rec = f.result()
                except Exception as e:  # an infrastructure fault voids the run, never the batch
                    rec = {"score": 0.0, "costUsd": 0.0, "judgeCostUsd": 0.0, "turns": None, "graders": [],
                           "error": f"runner fault: {e!r}"[:300]}
                spent += rec.get("costUsd", 0) + rec.get("judgeCostUsd", 0)
                if rec.get("error") and RUN_FAULT.search(rec["error"]):
                    partial, reason, pending = True, rec["error"][:160], []
                if arm == "routing-baseline":
                    routing[c["name"]]["baselineRuns"].append(rec)
                else:
                    (routing[c["name"]]["runs"] if arm == "routing" else result[c["name"]]["arms"][arm]).append(rec)
                print(f"done  {c['name']} {arm} #{i + 1}: score {rec.get('score')} fired {rec.get('fired', '-')} "
                      f"${rec.get('costUsd', 0):.3f} err {rec.get('error')}", file=sys.stderr, flush=True)
                save()
    save(complete=True)
    print(f"result: {out / 'result.json'} (spend ${spent:.4f}{', PARTIAL: ' + reason if partial else ''})", file=sys.stderr)
    return 0


def spread(xs):
    return max(xs) - min(xs) if xs else 0.0


def median(xs):
    # On an even count take the lower middle value, as phase 04 does, so the
    # reduction never rounds an arm toward its flattering side.
    return sorted(xs)[(len(xs) - 1) // 2] if xs else None


def facts(c):
    w, wo = c["arms"].get("with", []), c["arms"].get("without", [])
    new_surface = bool(wo) and all(r.get("skipped") for r in wo)
    ind = [[g for g in r.get("graders", []) if g.get("withOnly")] for r in w]
    ind_wo = [[g for g in r.get("graders", []) if g.get("withOnly")] for r in wo]
    errs = [str(r["error"]) for r in w + wo if r.get("error")]
    return {
        "case": c["name"], "w": w, "wo": wo, "new_surface": new_surface,
        "with": [r["score"] for r in w], "without": [r["score"] for r in wo],
        "has_indicator": any(ind), "fired": sum(1 for gs in ind if gs and all(g.get("passed") for g in gs)),
        # Only a baseline that loads the plugin records an indicator; None in the bare lane.
        "fired_wo": sum(1 for gs in ind_wo if gs and all(g.get("passed") for g in gs)) if any(ind_wo) else None,
        "cap_hits": [e for e in errs if CAP_ERROR.search(e)],
        "void_errors": [e for e in errs if not CAP_ERROR.search(e)],
        # Agent cost only: judge cost grades the run and is the same work in both arms.
        "cost_with": median([r.get("costUsd") or 0 for r in w]),
        "cost_without": median([r.get("costUsd") or 0 for r in wo]),
        "turns_with": median([r.get("turns") or 0 for r in w]),
        "turns_without": median([r.get("turns") or 0 for r in wo]),
        "follow_ups": (sum(r.get("followUps", 0) for r in w), sum(r.get("followUps", 0) for r in wo)),
    }


LABELS = {"bare": ("plugin", "bare"), "prior-executed": ("changed", "baseline")}


def classify(f, labels=LABELS["bare"]):
    sw, swo = f["with"], f["without"]
    mw, mwo = median(sw), median(swo)
    bar = max(spread(sw), spread(swo))
    f.update(median_with=mw, median_without=mwo, spread_with=spread(sw), spread_without=spread(swo),
             delta=None if mw is None or mwo is None else mw - mwo)
    if f.get("new_surface"):
        return "new-surface", "the baseline has no such skill: graded on the changed arm alone, not comparable"
    if f["void_errors"]:
        return "inconclusive", f"run error other than a turn or time cap: {f['void_errors'][0]}"
    if not sw or not swo or len(sw) != len(swo):
        return "inconclusive", f"arms uneven or empty ({len(sw)} {labels[0]} vs {len(swo)} {labels[1]} runs)"
    if not f["has_indicator"]:
        return "inconclusive", "no fired indicator: cannot tell a run of the skill from a second bare run"
    if f["fired"] < len(sw):
        return "inconclusive", f"skill fired in {f['fired']}/{len(sw)} {labels[0]} runs"
    if f.get("fired_wo") is not None and f["fired_wo"] < len(swo):
        return "inconclusive", f"skill loaded in {f['fired_wo']}/{len(swo)} {labels[1]} runs"
    if bar >= INCONCLUSIVE_SPREAD - EPS:
        return "inconclusive", f"spread {bar:.2f} too wide to resolve"
    if mw == 0 and mwo == 0:
        return "inconclusive", "both arms at the floor; the case discriminates nothing"
    if abs(f["delta"]) > bar + EPS:
        return ("improvement" if f["delta"] > 0 else "regression"), f"|delta| {abs(f['delta']):.2f} > spread {bar:.2f}"
    why = f"|delta| {abs(f['delta']):.2f} <= spread {bar:.2f}"
    if mw == 1 and mwo == 1 and bar < EPS:
        why += f"; ceiling: the {labels[1]} arm already does this"
    return "within-noise", why


def line(f, with_class, labels=LABELS["bare"]):
    head = f"[{f['class']}] " if with_class else ""
    s = (f"{head}{f['case']}: {labels[0]} {f['with']} vs {labels[1]} {f['without']}")
    if with_class:
        s += (f" (medians {f['median_with']} vs {f['median_without']}, spreads "
              f"{f['spread_with']:.2f} vs {f['spread_without']:.2f})")
    s += (f"; fired {f['fired'] if f['has_indicator'] else '-'}/{len(f['w'])}; cap hits {len(f['cap_hits'])}; "
          f"cost/run ${f['cost_with'] or 0:.4f} vs ${f['cost_without'] or 0:.4f}; "
          f"turns {f['turns_with']} vs {f['turns_without']}; follow-ups sent {f.get('follow_ups', (0, 0))[0]} vs {f.get('follow_ups', (0, 0))[1]}")
    if f["cap_hits"]:
        s += f"; cap errors: {sorted(set(f['cap_hits']))}"
    if f["void_errors"]:
        s += f"; errors: {f['void_errors']}"
    if with_class:
        s += f" -- {f['why']}"
        if f["class"] in ("improvement", "regression"):
            s += grader_evidence(f, labels)
    return s


def grader_evidence(f, labels=LABELS["bare"]):
    """Per scored grader: passes per arm, and where they differ, the plugin run
    a finding is addressed from (by the grader's own direction: the first plugin
    run that failed it when the plugin passed it less, the first that passed it
    when more) with that run's directory and recorded explanation."""
    out = []
    names = []
    for r in f["w"] + f["wo"]:
        for g in r.get("graders", []):
            if g.get("scored", True) and g["name"] not in names:
                names.append(g["name"])
    for n in names:
        pw = [g for r in f["w"] for g in r.get("graders", []) if g["name"] == n]
        pwo = [g for r in f["wo"] for g in r.get("graders", []) if g["name"] == n]
        a, b = sum(g.get("passed", False) for g in pw), sum(g.get("passed", False) for g in pwo)
        s = f"\n    grader {n}: {labels[0]} {a}/{len(pw)} vs {labels[1]} {b}/{len(pwo)}"
        # Rates, not counts: with unequal run counts, raw counts can reverse a difference.
        ra, rb = a / max(len(pw), 1), b / max(len(pwo), 1)
        if pw and pwo and abs(ra - rb) > EPS:
            want = ra > rb
            pick = next(((r, g) for r in f["w"] for g in r.get("graders", []) if g["name"] == n and bool(g.get("passed")) == want), None)
            if pick:
                r, g = pick
                s += (f"\n      address run (first {labels[0]} {'pass' if want else 'fail'}): {r.get('run', '?')}"
                      f" | {('audited: ' + g['auditReason']) if g.get('audited') else str(g.get('explanation', ''))[:200]}"
                      f" | evidence: {str(g.get('evidence', ''))[:300]!r}")
        out.append(s)
    return "".join(out)


def load(out):
    out = Path(out)
    if not (out / "result.json").exists():
        sys.exit(f"no result in {out}: the run did not complete; report it and stop")
    d = json.loads((out / "result.json").read_text())
    m = json.loads((out / "cases.json").read_text()) if (out / "cases.json").exists() else {}
    if isinstance(m, list):
        m = {"run": m, "dropped": []}
    return d, m


def routing_lines(outs):
    """Print each case's routing rate from the last directory it ran in, and
    return the routing spend per run round (the pilot's per-run cost)."""
    seen = {}
    for out in outs:
        p = Path(out) / "routing.json"
        if p.exists():
            for c in json.loads(p.read_text())["cases"]:
                for key, tag in (("runs", ""), ("baselineRuns", " (baseline)")):
                    if c.get(key):
                        seen[c["name"] + tag] = c[key]
    per_round = 0.0
    for n, rs in seen.items():
        # An errored routing run answered nothing: it counts as neither a fire nor a miss.
        ok = [r for r in rs if not r.get("error")]
        fired = sum(1 for r in ok if r.get("fired"))
        skills = sorted({s for r in ok for s in (r.get("skills") or []) if s})
        errs = [r["error"] for r in rs if r.get("error")]
        print(f"routing {n}: fired {fired}/{len(ok)}" + (f"; skills called {skills}" if skills else "; no skill called")
              + (f"; {len(errs)} errored run(s), not counted: {errs}" if errs else "")
              + (" -- does not route" if ok and not fired else "") + (" -- unmeasured" if not ok else ""))
        per_round += sum(r.get("costUsd", 0) + r.get("judgeCostUsd", 0) for r in rs) / len(rs)
    return per_round


def audit_list(c):
    """Every judged grade of the case, in both arms. A verdict rests on the arms'
    median run scores, and any grade moves a run's score. A run voided by an
    error other than a cap is left out: its grades never reach the verdict."""
    return [(r["run"], g["name"]) for arm in ("with", "without") for r in c["arms"].get(arm, [])
            if r.get("run") and not (r.get("error") and not CAP_ERROR.search(str(r["error"])))
            for g in r.get("graders", []) if g.get("scored", True) and g.get("type", "llm") in AUDITED_TYPES]


def apply_audit(out, raw):
    """Replace the judge's grade with the audited one wherever audit.json has it,
    and rescore. Returns (checked, overturned, unmatched entries)."""
    p = Path(out) / "audit.json"
    if not p.exists():
        return None
    entries = json.loads(p.read_text()).get("grades", [])
    runs = {r.get("run"): r for c in raw.values() for arm in ("with", "without") for r in c["arms"].get(arm, [])}
    unmatched, seen = [], {}
    for e in entries:
        g = next((g for g in runs.get(e.get("run"), {}).get("graders", []) if g["name"] == e.get("grader")), None)
        if g is None or not isinstance(e.get("passed"), bool):
            unmatched.append(e)
            continue
        g.setdefault("judgePassed", g.get("passed"))
        g.update(passed=e["passed"], audited=True, auditReason=e.get("reason", ""))
        seen[(e["run"], e["grader"])] = g  # a later entry for the same grade replaces an earlier one
    checked = len(seen)
    overturned = sum(g["judgePassed"] != g["passed"] for g in seen.values())
    for r in runs.values():
        if r.get("graders"):
            r["score"] = score(r["graders"])
    return checked, overturned, unmatched


def cmd_reduce(a):
    if not a.pilot and len(a.out) > 1:
        sys.exit("a full reduction reads one run directory")
    if not a.pilot and a.exclude:
        sys.exit("--exclude on a full reduction would reclassify measured cases; drops are decided at the pilot")
    by_case, expected, dropped, spend, partial, reasons, raw = {}, [], [], 0.0, False, [], {}
    for out in a.out:
        d, m = load(out)
        spend += d.get("costUsd") or 0
        partial |= bool(d.get("partial"))
        if d.get("partial"):
            reasons.append(d.get("partialReason"))
        for n in m.get("run", []):
            if n not in expected:
                expected.append(n)
        dropped = sorted(set(dropped) | set(m.get("dropped", [])))
        for c in d["cases"]:
            raw[c["name"]] = c
    audit = None if a.pilot else apply_audit(a.out[-1], raw)
    by_case = {n: facts(c) for n, c in raw.items()}
    expected = [n for n in expected if n not in dropped]
    dropped = sorted(set(dropped) | set(a.exclude or []))
    expected = [n for n in expected if n not in dropped]
    rows = [by_case[n] for n in by_case if n not in dropped]
    ran = {f["case"] for f in rows}
    m0 = load(a.out[-1])[1]
    planned = m0.get("runs")
    labels = LABELS[m0.get("against", "bare")]
    print(f"spend: ${spend:.4f}" + (f"   PARTIAL: {reasons}" if partial else ""))
    print(f"model {m0.get('model')}; judge {', '.join(load(a.out[-1])[0].get('judgeModels') or []) or m0.get('judge_model')}; "
          f"runs per arm {planned}; routing turn cap {m0.get('routing_turns')}")
    routing_spend = routing_lines(a.out)

    if a.pilot:
        for f in rows:
            print(line(f, False, labels) + grader_evidence(f, labels))
        for n in expected:
            if n not in ran:
                print(f"{n}: did not run")
        for n in dropped:
            print(f"{n}: dropped from this pass")
        per_round = routing_spend
        for c in (raw[f["case"]] for f in rows):
            rs = c["arms"].get("with", []) + c["arms"].get("without", [])
            per_round += sum(r.get("costUsd", 0) + r.get("judgeCostUsd", 0) for r in rs) / max(len(c["arms"].get("with", [])), 1)
        why = ("every case dropped" if not rows and dropped else "a partial pilot" if partial
               else "a case that did not run" if set(expected) - ran else "no cost recorded" if per_round <= 0 else None)
        if why:
            print(f"projection: unavailable ({why}); do not run the full pass")
            return 3
        print(f"projection: {len(rows)} cases x {a.pilot} runs (2 performance arms, plus routing) ~= ${per_round * a.pilot:.2f} at list price"
              f"; ceiling {CEILING_FACTOR}x = ${per_round * a.pilot * CEILING_FACTOR:.2f}")
        return 0

    for f in rows:
        f["class"], f["why"] = classify(f, labels)
    for n in expected:
        if n not in ran:
            rows.append({"case": n, "class": "inconclusive", "why": "never ran", "w": [], "wo": [], "with": [], "without": [],
                         "has_indicator": False, "fired": 0, "cap_hits": [], "void_errors": [], "cost_with": None,
                         "cost_without": None, "turns_with": None, "turns_without": None, "median_with": None,
                         "median_without": None, "spread_with": 0, "spread_without": 0})
    for n in dropped:
        rows.append({"case": n, "class": "inconclusive", "why": "dropped from this pass", "w": [], "wo": [],
                     "with": [], "without": [], "has_indicator": False, "fired": 0, "cap_hits": [], "void_errors": [],
                     "cost_with": None, "cost_without": None, "turns_with": None, "turns_without": None,
                     "median_with": None, "median_without": None, "spread_with": 0, "spread_without": 0})
    # Regressions worst first, improvements largest first (phase 05's ranking).
    rows.sort(key=lambda f: (ORDER[f["class"]], -abs(f["delta"]) if f.get("delta") is not None else 0))
    for f in rows:
        print(line(f, True, labels))
    comparable = [f for f in rows if f["class"] != "new-surface"]
    cw = sum(f["cost_with"] or 0 for f in comparable)
    cwo = sum(f["cost_without"] or 0 for f in comparable)
    print(f"cost ratio (sum of per-case median agent cost per run, {labels[0]} / {labels[1]}): "
          + (f"{cw / cwo:.2f}x (${cw:.4f} / ${cwo:.4f})" if cwo else "n/a"))
    classes = {f["class"] for f in rows}
    todo = [t for n in raw if n not in dropped for t in audit_list(raw[n])]
    if not audit and not todo:
        print("audit: no judged grades to re-decide")
    if audit:
        checked, overturned, unmatched = audit
        print(f"audit: {checked} grades re-decided from the session and workspace, {overturned} overturned"
              + (f" (judge agreement {(checked - overturned) / checked:.0%})" if checked else "")
              + (f"; {len(unmatched)} entries match no grade: {unmatched[:3]}" if unmatched else ""))
        done = {(r.get("run"), g["name"]) for c in raw.values() for arm in ("with", "without")
                for r in c["arms"].get(arm, []) for g in r.get("graders", []) if g.get("audited")}
        todo = [t for t in todo if t not in done]
    if todo:
        # Audited grades can move a grader's pass rates, so the list is re-read after
        # each audit until nothing a verdict turns on is left unaudited.
        print(f"audit: {len(todo)} grade(s) to re-decide before the verdict:")
        for run, n in todo:
            print(f"  {run} {n}")
        print("verdict: held until the audit")
        return 4
    incomplete = partial or set(expected) - ran or any(
        len(f["w"]) != len(f["wo"]) or (planned and len(f["w"]) < planned) for f in rows if f["case"] in ran)
    # A confirmed regression was measured on cases that completed, so it outranks
    # withholding; hiding it under "did not complete" would lose the catch.
    if "regression" in classes:
        v = "net-regression" + (" (incomplete run)" if incomplete else "")
    elif incomplete:
        v = "withheld (the run did not complete: a partial result, a case that never ran, or arms cut short)"
    elif "inconclusive" not in classes and "improvement" in classes:
        v = "net-improvement"
    else:
        v = "no-measurable-change"
    print(f"verdict: {v}")
    return 0


def cmd_sandbox(a):
    d = Path(a.dir).resolve()
    cmd = sandboxed(a.command, d)
    if cmd is None:
        sys.exit("this OS offers no sandbox to run it in")
    return subprocess.run(cmd, cwd=d).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.set_defaults(fn=cmd_check)
    r = sub.add_parser("run")
    r.add_argument("--plugin-dir", required=True, help="the plugin (the changed version, with --baseline-dir)")
    r.add_argument("--baseline-dir", help="the baseline version of the same plugin: its arm invokes the skill instead of running bare")
    r.add_argument("--cases", required=True, help="case corpus directory, outside the plugin")
    r.add_argument("--out", required=True, help="run directory, outside the plugin and the corpus")
    r.add_argument("--model", required=True)
    r.add_argument("--runs", type=int, default=3)
    r.add_argument("--case", nargs="+", help="case-name globs, e.g. '<skill>-*'")
    r.add_argument("--exclude", nargs="*", help="case names dropped from this pass")
    r.add_argument("--max-cost-usd", type=float, help="list-price ceiling over sessions and judging, checked before each run starts")
    r.add_argument("--scaffold", action="store_true", help="required: acknowledges the setup scripts run on this machine")
    r.add_argument("--measure", choices=["performance", "routing", "both"], default="both")
    # A request that routes reaches its skill before the work starts, so a few turns
    # answer whether it fired, and the cap keeps a routing run cheap.
    r.add_argument("--routing-turns", type=int, default=4, help="turn cap on a routing run")
    r.add_argument("--judge-model", default="haiku", help="model for judged graders (an alias resolves to the current id, recorded in result.json)")
    r.add_argument("-j", "--jobs", type=int, default=1, help="runs at once")
    r.set_defaults(fn=cmd_run)
    s = sub.add_parser("reduce")
    s.add_argument("out", nargs="+", help="the run directory given to `run --out` (several pilot directories with --pilot)")
    s.add_argument("--exclude", nargs="*", help="cases dropped after the last run")
    s.add_argument("--pilot", type=int, metavar="N", help="pilot mode: facts and the projection for N runs per arm")
    s.set_defaults(fn=cmd_reduce)
    x = sub.add_parser("sandbox")
    x.add_argument("dir", help="the directory the command runs in and may write to")
    x.add_argument("command", nargs=argparse.REMAINDER, help="the command, after --")
    x.set_defaults(fn=cmd_sandbox)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
