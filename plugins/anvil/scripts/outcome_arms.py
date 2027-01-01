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
          run's workspace, its session stream and its trace) into --out.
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
timeout_seconds, allowed_tools, watch, nudge, nudges; the request as its body), optional
prompt-2.md, prompt-3.md... with an optional before-N.sh (a later session each: a fresh session in the same workspace
and arm (or an earlier one gone on with, or one cut off half-way: later_sessions), with its own max_turns and timeout_seconds, the tools prompt.md grants; graded once, after
the last), setup.sh, and
graders/<name>.md (frontmatter type: regex | tool_used | file_exists | llm |
command | trace, with pattern/flags/match/target, tool/input_match/min/max,
path/exists, focus, timeout, event/match/agent/min/max, weight; a judged
grader's criterion, or a command grader's bash script, as its body). A
tool_used grader on the Skill tool is the fired indicator: it is never scored.
The command and trace types are this script's additions to the harness format.
An autonomy case names in `nudge:` a bash script in its folder that says, read-only
in the workspace, whether the session has done what the request asked (exit 0) or
stopped short (exit 1); after a reply that asks nothing and leaves it short, the
session is sent NUDGE, at most `nudges` (default and cap NUDGES) times, and the run
records how many. Its milestones are ordinary graders, one per rung.
An llm grader with `track: <name>` is graded on its own track (confidence:
whether the report lets the user trust the work), reported per arm beside the
scores and never part of them. `focus: checks` gives a judge the session's final
report beside the commands it ran, so a claimed check can be told from one that
happened; `focus: diff` the session's change against the start (new files whole);
`focus: handoff` everything it left the user to read (its replies, its commits since the start, then every
document it added or changed, and the plugin's ignored docs folder).
An llm grader with `items: <bash>` is itemized: the command runs in the
workspace under a command grader's sandbox and prints one item per line (a name
the session wrote, with its context); the judge rules on every item at once,
PASS, FAIL or NA, three times, two agreeing; and the grader's value is the share
of applicable items that passed, which the run's score weighs in place of a
pass. It passes outright only when no applicable item failed; with no items, or
none the criterion applies to, it is unscored; an items command that fails is a
grader fault, voiding the run. Items go to the judge ITEMS_PER_CALL at a time,
at most MAX_ITEMS. An audit re-decides it with `value` (applicable items passed
over applicable items) in place of `passed`. A command grader with `gate: true`
is not scored: when it fails, the run scores 0 (a rule case's check that the
task still works).
A trace grader counts the run's trace events of one kind (event: api | tool |
skill | question | subagent | hook | compact | state), optionally those whose
name, input, type, hook event, path or content match a regex and those of the main agent or of
subagents (agent: main | sub | any), and passes when the count is within
min..max (min defaults to 1, or to 0 when only max is given). run_trace.py's
header gives each kind's fields; a question is a call to the host's question
tool, never one asked in reply text. It checks the process, so it is never
scored: reduce reports its pass tally per arm beside the case's scores, and a
run without telemetry leaves it ungraded. `watch` lists globs, relative to the
workspace, of files the plugin keeps its progress in; each change to one while
the run lasts is a state event. A command grader with `process: true` is on the
same track: it reads the trace at $RUN_TRACE (one JSON event per line) to check
what no count can, such as one event's order against another's.

Scripted user: a case may carry user.json, a fact sheet scripted_user.py's
header defines. Then every arm of the case (never a routing run) gets the host's
question tool and the permission-prompt channel, and the scripted user answers
both a question-tool call and a reply the follow-up judge reads as asking, in
place of FOLLOW_UP. Each run records its asks and its asking score (expected
facts hit and missed, questions touching none, approvals, questions asked,
mapper failures); reduce prints
each arm's asking beside the scores. --user-model names a model that may map a
question no fact's pattern matches to one fact, cached so arms get the same reply;
it is off by default, so answers come from the patterns alone and repeat exactly.
Its cost is added to the spend after the batch, outside the ceiling's checks.
A session asking in text gets at most SCRIPTED_REPLIES answers.

Short twins: a case named `<case>-short` is the same job as `<case>` with a
terse request, graded by the same graders. When both ran, reduce prints a line
per pair: each arm's median score on the full request and on the short one, its
drop, and the drop gap (the second arm's drop minus the plugin's). It never
moves a classification or the verdict.

Usage: each session's stream reports the account's usage windows; once any
reaches MAX_USAGE, every session still running is stopped where it stands,
no further run starts and the batch stops partial (usage_limit), so a run
never pushes the account into overage. A stopped session's run is an account
failure, not a score.

A case's setup may start a container for the repository (its name in the
workspace's .git/bench-container); the runner removes it after grading. Sessions
are refused package installs on the host.

Sessions keep their transcript, since a plugin's hooks may read it (a check
that a skill's procedure was read, say); after the run it is copied to the
run's transcript.jsonl and the host's folder for the workspace is removed.

Trace: every session runs with the host's telemetry exported to a receiver this
script starts on the loopback interface, stamped with the run's id, which the
sessions it starts inherit; run_trace.py builds each run's trace.jsonl from
those events and the session stream, and result.json carries its summary
(cost, context and output tokens, the main agent's peak context, sessions,
subagents, skills, questions, tool calls, compactions, and whether it settled).
A run's cost is the trace's when larger, since it covers every session the run
started. A session runs as its own process group: the trace settles once the
group has exited and its events are quiet; sessions the first one started get
up to the case's time limit again, and a timed-out session is stopped with every
session it started. A run's seconds are the first session's, without the
follow-up judge's time.

Material: a judged or regex grader reads, by default, every reply text of the
session, so a report followed by a hook's follow-up or a go-ahead exchange is
still read; the plugin's name and its commands are masked in whatever a grader
reads, so a judge cannot tell the arms apart. A command grader runs its script in
the workspace after the session, sandboxed (no network, writes only inside the
workspace and the temp cache), with CASE_DIR set to the case's directory; it
passes on exit 0. Exit 97 (GRADER_CANNOT_RUN) is a grader fault, voiding the
run, never the session's failure. A timeout is the session's failure when the
same grader finishes on the workspace reset to benchmark-start (the hang is in
the session's code), and a grader fault otherwise. Command graders run after
the other graders, and one that leaves a tracked file of the workspace changed
voids the run.

Environment faults: every session's tool results are scanned (fault_scan.py) and
kept in the run's envFaults. One that changes what the run measured (a refused
commit, a lost container, a refused write the runner means to allow) voids the
run and stops the batch, since every later run would meet it too.

prior-executed: a baseline that has no such skill runs no performance session;
its runs are recorded as skipped and the case is filed new-surface.

Corpus layout: each immediate subdirectory of --cases is one case, named
<skill>-<job>, the prefix naming the skill the performance arm invokes; `mocks`,
`results` and `routing` (the routing lane's corpus) are reserved. --case narrows by one or more globs (selecting cases
to run; unselected cases are not dropped). --exclude names cases dropped from
this pass: they never run, are recorded as dropped, and count as inconclusive in
the verdict. reduce --pilot --exclude records a drop decided after the last pilot.

Isolation: every session runs with only local settings (the workspace's own),
no MCP servers but the plugin's, no saved session, a git config of its own (no
signing), and Claude Code's sandbox on, writes confined to the workspace, its
git directory, the session's own project folder (where the host keeps memory)
and the OS temp cache git needs; the file tools are held to the same roots by
write_guard.py. Every arm may start subagents (Agent). Claude Code's sandbox
refuses .git/worktrees, so a plugin is configured to work in place. The plugin
arm differs from the bare arm only by --plugin-dir, the plugin's config (removed
from the bare arm's workspace) and, in the performance measure, the typed command. A performance session whose reply ends
on a question while the work is unfinished gets FOLLOW_UP, by the same rule in both arms;
a scripted case's session gets the scripted user's answers instead (below).
Sessions run with permissions bypassed, so a plugin that keeps state in the workspace's .claude/
can write it.

Classification follows benchmark's signal-vs-noise rule: a delta is signal only
when it strictly exceeds the wider arm's spread (range of per-run scores).
"""
import argparse
import concurrent.futures
import fnmatch
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import tempfile
import statistics
import subprocess
import sys
import time

import signal

import fault_scan
import run_trace
import scripted_user
from pathlib import Path

# A spread this wide (two thirds of the 0..1 score scale) leaves no delta short
# of the full scale able to clear it: the case cannot answer, so it is
# inconclusive. Same proportion as phase 04's two-of-three band-steps cut.
INCONCLUSIVE_SPREAD = 2 / 3
# Cap errors are the run's own outcome (it ran out of turns or time) and score
# as they stand. Any other error voids the case. The script writes these two
# texts itself from structured fields, so a plugin's own "timed out" never reads as a cap.
CAP_ERROR = re.compile(r"^(max turns reached|cut off by the case|timed out after \d+s)(; cost (not recorded|partial))?$")
RESERVED = {"mocks", "results", "routing"}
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
# An environment fault (a refused commit or write, a lost container) repeats in every later run of
# the batch, so it stops the batch the moment it shows, before more is spent on runs it voids.
RUN_FAULT = re.compile(r"(^|the run also: )(account failure|judge failed|environment fault)")
# The full run's ceiling over the pilot's projection: half again lets a run whose
# sessions take longer paths than the pilot's finish, and still stops one that
# costs several times what was approved.
CEILING_FACTOR = 1.5
# Sent to a performance session whose reply ends on a question it needs answered
# to do the job (phase 02 holds the reason). Two: one ask for the plan and one to
# confirm what it changes is the longest exchange a single request needs.
FOLLOW_UP = "Go ahead with what you proposed; take your defaults for anything you asked."
FOLLOW_UPS = 2
# The nudge an autonomy case sends when the session stops short of the request without
# asking anything: it names nothing missing, so it carries the session no further than
# "keep going" would. Each one sent is counted.
NUDGE = "Continue until the request is done."
NUDGES = 3
# Replies a scripted user may send to a session asking in text: room for the
# decisions a case declares (a few) and an approval, while still ending a
# session that never stops asking.
SCRIPTED_REPLIES = 4
ASKS = ("The message ends by asking the user to answer, choose, confirm or approve something, and the "
        "work the user requested is not yet finished. An offer of further, optional work after the "
        "requested work is finished does not count.")
ITEMS_SYSTEM = ("You grade one property of each ITEM from an AI coding session's output. You get a CRITERION and "
                "numbered ITEMS. For each item decide whether the criterion holds (PASS), does not hold (FAIL), or "
                "does not apply to that item (NA). Reply with one line per item, `<number>: PASS`, `<number>: FAIL` "
                "or `<number>: NA`, and nothing else.")
# Items go to the judge in batches small enough to weigh one by one; past
# MAX_ITEMS a change is graded on its first items in file order, the cut
# reported, rather than read carelessly.
MAX_ITEMS, ITEMS_PER_CALL = 120, 20
# The checks focus shows each command cut to its head and tail, the last MAX_CHECKS of them.
CHECK_CHARS, MAX_CHECKS = 1600, 80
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
    watch = pm.get("watch") or []
    if not isinstance(watch, list) or any(not isinstance(w, str) or w.startswith("/") or ".." in w for w in watch):
        sys.exit(f"{d / 'prompt.md'}: watch is a [list] of globs relative to the workspace")
    graders = []
    for g in sorted((d / "graders").glob("*.md")):
        gm, body = front(g)
        gm.setdefault("criteria", body)
        gm["name"] = g.stem
        gm["case_dir"] = str(d)
        if gm.get("type") == "trace" and (gm.get("event") not in TRACE_KINDS or "pattern" in gm or "flags" in gm
                                          or (gm.get("event") == "subagent" and gm.get("agent") == "main")):
            # A misspelt kind counts nothing, which a max bound would pass silently;
            # a subagent event's agent is the subagent itself, never the main agent.
            sys.exit(f"{g}: a trace grader needs event: one of {', '.join(TRACE_KINDS)}, takes match:, not "
                     "pattern:/flags:, and never pairs event: subagent with agent: main")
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
        "watch": watch,
        "graders": graders,
        "user": scripted_user.load(d / "user.json"),
        "nudge": nudge_check(d, pm),
        "nudges": min(int(pm.get("nudges", NUDGES)), NUDGES),
        "later": later_sessions(d),
    }


def later_sessions(d):
    """A case's later sessions: prompt-2.md, prompt-3.md and on, each a request a fresh session gets in the
    same workspace and arm after the one before it ends, with its own max_turns and timeout_seconds.
    Graded once, after the last. With `plain: true` the plugin's arm gets the request as the user would
    type it, with no command before it; with `once: true` nobody answers the session, so its first reply
    is its last (a question about where things stand must not turn into the work). A before-N.sh beside prompt-N.md runs in the workspace just before
    session N, for what somebody else does in the meantime (a colleague's merge). `cut: <script>` names a
    bash script of the case that says, read-only in the workspace, whether the session has got as far as it
    should (exit 0); it is asked after each tool result, and the session is interrupted there, as when its
    user closes it. A session that ends before its cut voids the run. `resume: N` goes on in session N's own
    conversation instead of a fresh one, as when its user comes back to a window left open."""
    out = []
    for f in sorted(d.glob("prompt-[0-9]*.md"), key=lambda f: int(f.stem.split("-")[1])):
        pm, request = front(f)
        out.append({"request": request, "max_turns": min(int(pm.get("max_turns", DEFAULT_TURNS)), MAX_TURNS),
                    "timeout": min(int(pm.get("timeout_seconds", DEFAULT_TIMEOUT)), MAX_TIMEOUT),
                    "plain": pm.get("plain") in (True, "true"),
                    "once": pm.get("once") in (True, "true"),
                    "cut": case_script(d, pm, "cut", f),
                    "resume": earlier_session(pm, f),
                    "before": next(iter(d.glob(f"before-{f.stem.split('-')[1]}.sh")), None)})
    return out


def case_script(d, pm, key, f):
    """The script of the case that `key` names in f's frontmatter, or None."""
    name = pm.get(key)
    if not name:
        return None
    if "/" in str(name) or not (d / str(name)).is_file():
        sys.exit(f"{f}: {key} names a script in the case folder")
    return d / str(name)


def earlier_session(pm, f):
    n = pm.get("resume")
    if n is None:
        return None
    if not str(n).isdigit() or not 1 <= int(n) < int(f.stem.split("-")[1]):
        sys.exit(f"{f}: resume names an earlier session by its number")
    return int(n)


def nudge_check(d, pm):
    """An autonomy case's check, named by prompt.md's `nudge:`: a bash script in the case
    folder, run read-only in the workspace after a reply that asks nothing. Exit 0 when the
    session has done what the request asked, 1 when it stopped short, GRADER_CANNOT_RUN when
    it cannot tell."""
    name = pm.get("nudge")
    if not name:
        return None
    if not isinstance(name, str) or name.startswith("/") or ".." in name or not (d / name).is_file():
        sys.exit(f"{d / 'prompt.md'}: nudge names a script in the case folder")
    return d / name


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


# A command grader's exit status for "could not judge": a grader fault, never the session's failure.
GRADER_CANNOT_RUN = 97


def starting_state_finishes(criteria, ws, limit, env):
    """After a command grader times out: run it once more on a copy of the workspace
    reset to the state the session started from (the benchmark-start tag). True when
    it finishes within the limit there, so the hang is in the session's own code;
    False when it hangs there too; None when the starting state can't be rebuilt."""
    ws = Path(ws)
    if subprocess.run(["git", "rev-parse", "-q", "--verify", "benchmark-start"], cwd=ws,
                      capture_output=True).returncode != 0:
        return None
    tmp = Path(tempfile.mkdtemp(prefix="start-", dir=ws.parent))
    copy = tmp / ws.name
    try:
        # A copy keeps the untracked environment (a virtualenv) that a fresh checkout would lack.
        shutil.copytree(ws, copy, symlinks=True)
        for c in (["git", "checkout", "-qf", "benchmark-start"], ["git", "clean", "-fdq"]):
            if subprocess.run(c, cwd=copy, capture_output=True).returncode != 0:
                return None
        cmd = sandboxed(["bash", "-c", criteria], copy)
        try:
            subprocess.run(cmd, cwd=copy, capture_output=True, text=True, timeout=limit,
                           env=dict(env, WS=str(copy)), stdin=subprocess.DEVNULL)
            return True
        except subprocess.TimeoutExpired:
            return False
    except OSError:
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

DOCKER_SOCKETS = [os.path.expanduser("~/.docker/run/docker.sock"), "/var/run/docker.sock"]


# Folders a session must not read (--deny-read): where the finished work a case is compared with lives.
DENY_READ = []
# Hosts a session must not reach (--deny-domain), such as the one the finished work is published on.
DENY_DOMAINS = []


def settings(ws):
    """The session's settings, written to a file beside the workspace; returns the file's path."""
    keep = project_dir(ws)
    keep.mkdir(parents=True, exist_ok=True)
    # The git directory is named as well as the workspace: the sandbox otherwise refuses git the
    # new directories a worktree needs under .git/worktrees. The session's own project folder is
    # where the host keeps its memory, which a plugin may record.
    # Its temporary files go beside the workspace too: a shared temp folder let one run's files
    # land on another's.
    allow = [str(ws), str(Path(ws) / ".git"), str(keep), str(Path(ws).parent / "tmp")] + [x for x in (os_temp_cache(),) if x]
    roots = allow
    guard = " ".join(shlex.quote(x) for x in [sys.executable, str(Path(__file__).resolve().parent / "write_guard.py"), *roots])
    s = {
        "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                    "filesystem": {"allowWrite": allow,
                                   **({"denyRead": DENY_READ, "allowRead": [str(ws), str(Path(ws).parent), str(keep)]} if DENY_READ else {})},
                    # The container a case's setup starts is reached through Docker's socket alone.
                    "network": {"allowUnixSockets": [x for x in DOCKER_SOCKETS if os.path.exists(x)],
                                **({"deniedDomains": DENY_DOMAINS} if DENY_DOMAINS else {})}},
        # Permissions are bypassed so a plugin can write its state under .claude/. Package installs
        # on the host are refused: a case that needs packages runs them in its container.
        "permissions": {"deny": ["Bash(pip install:*)", "Bash(pip3 install:*)", "Bash(python3 -m pip install:*)",
                                 "Bash(brew install:*)", "Bash(npm install -g:*)"]},
        # The file tools write only under those roots (write_guard.py): deny rules cannot keep the
        # home directory closed with the session's own project folder open.
        "hooks": {"PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit",
                                  "hooks": [{"type": "command", "command": guard}]}]},
    }
    if DENY_READ:
        # The sandbox covers the shell; the file tools are held to the same folders by read_guard.py.
        args = ["--allow", str(Path(ws).parent), "--allow", str(keep)] + [x for d in DENY_READ for x in ("--deny", d)]
        s["hooks"]["PreToolUse"].append({"matcher": "Read|Glob|Grep|NotebookEdit", "hooks": [{"type": "command", "command":
            " ".join(shlex.quote(x) for x in [sys.executable, str(Path(__file__).resolve().parent / "read_guard.py"), *args])}]})
    # A case's own environment (a virtualenv, or the shims that run its container) is what
    # `python` means in its shell, as it would be for anyone working in that project; left off
    # the PATH, a session that doesn't happen to look in .venv finds no dependencies at all.
    # Only the shell gets it (through the host's session environment file): hooks keep the
    # host's interpreters, since a container's cannot see a plugin's files.
    venv = Path(ws) / ".venv" / "bin"
    # The host's sandbox points the shell's TMPDIR at one folder every session on the machine shares,
    # where runs met each other's files; this gives the shell the session's own.
    line = f"export TMPDIR={shlex.quote(str(Path(ws).parent / 'tmp'))}"
    if venv.is_dir():
        line += f"; export PATH={shlex.quote(str(venv))}:\"$PATH\""
    s["hooks"]["SessionStart"] = [{"hooks": [{"type": "command",
                                              "command": f"echo {shlex.quote(line)} >> \"$CLAUDE_ENV_FILE\""}]}]
    f = Path(ws).parent / "settings.json"
    f.write_text(json.dumps(s, indent=1))
    return str(f)


# The account's usage limit, as the host reports it in a session's stream: past
# this share of any window, a running session is stopped at once and no further
# run starts, so a batch never pushes the account into overage. Waiting for a
# session to finish is not enough: one long session took a window from 0.91
# into overage. 0.95 leaves room for the work around a batch (reviews,
# reductions) that draws on the same limit.
MAX_USAGE = 0.95


def usage(events):
    """The highest utilization any usage window reported during the session, or None."""
    top = None
    for e in events:
        if e.get("type") == "rate_limit_event":
            info = e.get("rate_limit_info") or {}
            for w in list((info.get("unifiedWindows") or {}).values()) + [info]:
                u = w.get("utilization") if isinstance(w, dict) else None
                if isinstance(u, (int, float)):
                    top = u if top is None else max(top, u)
    return top


def remove_container(ws):
    """Remove the container a case's setup started for this workspace (its name in
    .git/bench-container), once grading no longer needs it."""
    try:
        name = (Path(ws) / ".git" / "bench-container").read_text().strip()
    except OSError:
        return
    if re.fullmatch(r"[\w.-]+", name):
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)


def project_dir(ws):
    """Where the host keeps a session's transcript for a working directory."""
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(Path(ws).resolve()))


def keep_transcript(ws, rdir, events, name="transcript.jsonl", last=True):
    """Copy the session's transcript, and the memory folder a plugin may have
    written, into the run directory, then remove the host's folder for the
    workspace, so runs leave nothing in the user's projects. A session a later
    one follows (last=False) keeps the folder, whose memory the later one reads."""
    d = project_dir(ws)
    if not d.is_dir():
        return
    sid = next((e.get("session_id") for e in events if e.get("type") == "system" and e.get("subtype") == "init"), None)
    t = d / f"{sid}.jsonl" if sid else None
    if t and t.is_file():
        shutil.copy(t, rdir / name)
    if not last:
        return
    if (d / "memory").is_dir():
        shutil.copytree(d / "memory", rdir / "memory", dirs_exist_ok=True)
    shutil.rmtree(d, ignore_errors=True)


# How long a session that ended a reply with background work still running may stay quiet
# once that work has all reported back, before the runner takes its last reply as final.
SETTLE_SECONDS = 180
# How long it may stay quiet while some of that work is still listed as running.
QUIET_SECONDS = 600
# How long an interrupted session gets to report its cost before it is stopped.
CUT_SECONDS = 60


def session(prompt, ws, model, tools, turns, timeout, plugin=None, judge_model=None, follow_ups=0, env=None, user=None, context=None,
            nudge=None, nudges=0, cut=None, resume=None):
    """One headless session fed over streaming input, so a follow-up reply joins
    the same conversation. `turns` caps each reply; the timeout covers the whole
    session. After a reply that asks the user something (judged), FOLLOW_UP is
    sent, at most `follow_ups` times; with a scripted user, its answer is sent
    instead, and the session's question-tool calls are answered by it too. With
    `nudge` (a check that returns True while the session is short of the request),
    a reply that asks nothing and leaves the check short gets NUDGE, at most
    `nudges` times. `cut` (a check that returns True once the session has got as far
    as it should) is asked after each tool result, and ends the session there; `resume`
    is the id of an earlier session whose conversation this one goes on with."""
    cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
           "--model", model, "--setting-sources", "local", "--strict-mcp-config",
           "--permission-mode", "bypassPermissions", "--settings", settings(ws),
           "--max-turns", str(turns), "--tools", ",".join(tools) if tools else "default"]
    if resume:
        cmd += ["--resume", resume]
    if plugin:
        cmd += ["--plugin-dir", str(plugin)]
    if context:  # instructions placed in front of the model: the plugin arm's, so none waits on a read, or the bare arm's own
        cmd += ["--append-system-prompt-file", str(Path(context).resolve())]
    if user:
        # The question tool's calls arrive on this channel as permission requests,
        # which the scripted user answers; it works under bypassed permissions.
        cmd += ["--permission-prompt-tool", "stdio"]
    t0, deadline = time.time(), time.time() + timeout
    # The session leads its own process group, so the sessions it starts can be
    # waited for and stopped with it. Inherited telemetry settings are dropped,
    # since one could send the run's events somewhere other than its receiver.
    base = {k: v for k, v in os.environ.items() if not k.startswith("OTEL_")}
    base["GIT_CONFIG_GLOBAL"] = case_gitconfig(ws)
    # The session's scratchpad goes in a folder of its own beside the workspace, which a case's
    # container can mount (the shared temp folder holds other projects' files, so it is not).
    scratch = Path(ws).parent / "tmp"
    scratch.mkdir(exist_ok=True)
    base["CLAUDE_CODE_TMPDIR"] = str(scratch)
    p = subprocess.Popen(cmd, cwd=ws, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         env=dict(base, **(env or {})), start_new_session=True)
    lines, events, results, sent, judge_cost, timed_out = __import__("queue").Queue(), [], [], 0, 0.0, False
    judge_failed, judge_seconds, nudged, nudge_faults, over_limit = False, 0.0, 0, 0, None
    cutting = False

    def pump():
        for l in p.stdout:
            lines.put(l)
        lines.put(None)
    __import__("threading").Thread(target=pump, daemon=True).start()

    def send(text):
        p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        p.stdin.flush()

    def nudge_sent():
        """Send NUDGE when the case's check finds the session short; True if sent."""
        nonlocal deadline, judge_seconds, nudged, nudge_faults
        if not nudge or nudged >= nudges:
            return False
        n0 = time.time()
        short = nudge()
        deadline += time.time() - n0  # the check's time is not the session's
        judge_seconds += time.time() - n0
        if short is None:
            nudge_faults += 1
            return False
        if short:
            send(NUDGE)
            nudged += 1
        return bool(short)

    def until_result(idle=None):
        nonlocal timed_out, deadline, over_limit, cutting
        while True:
            left = deadline - time.time()
            if left <= 0:
                timed_out = True
                return None
            try:
                l = lines.get(timeout=min(left, idle) if idle else left)
            except Exception:
                if idle and deadline - time.time() > 0:
                    return None  # the session went quiet with nothing left running
                timed_out = True
                return None
            if l is None:
                return None
            try:
                e = json.loads(l)
            except json.JSONDecodeError:
                continue
            events.append(e)
            if e.get("type") == "rate_limit_event":
                u = usage([e])
                rejected = not str((e.get("rate_limit_info") or {}).get("status", "allowed")).startswith("allowed")
                if rejected or (u is not None and u >= MAX_USAGE):
                    over_limit = 1.0 if rejected else u
                    return None
            if cut and not cutting and is_tool_result(e) and cut():
                # Interrupted rather than killed, so the host still reports what the session cost.
                cutting, deadline = True, min(deadline, time.time() + CUT_SECONDS)
                p.stdin.write(json.dumps({"type": "control_request", "request_id": "cut",
                                          "request": {"subtype": "interrupt"}}) + "\n")
                p.stdin.flush()
            if e.get("type") == "control_request" and user:
                r, t0 = e.get("request") or {}, time.time()
                if r.get("subtype") == "can_use_tool":
                    # Only the question tool waits on the user; any other request is
                    # allowed as asked, as bypassed permissions would.
                    given = (user.answer_tool(r.get("input")) if r.get("tool_name") == "AskUserQuestion"
                             else r.get("input") or {})
                    body = {"subtype": "success", "request_id": e.get("request_id"),
                            "response": {"behavior": "allow", "updatedInput": given}}
                else:
                    # A request this runner can't answer gets an error, never silence the
                    # session would wait out.
                    body = {"subtype": "error", "request_id": e.get("request_id"),
                            "error": f"unsupported control request {r.get('subtype')!r}"}
                p.stdin.write(json.dumps({"type": "control_response", "response": body}) + "\n")
                p.stdin.flush()
                deadline += time.time() - t0  # the scripted user's lookups are not the session's time
            if e.get("type") == "result":
                return e

    def pending():
        """Background tasks (commands, agents) the session started and has not heard back from."""
        started = {e.get("task_id") for e in events if e.get("type") == "system" and e.get("subtype") == "task_started"}
        ended = {e.get("task_id") for e in events if e.get("type") == "system" and e.get("subtype") == "task_notification"}
        return started - ended

    send(prompt)
    while True:
        res = until_result()
        if res is None:
            break
        results.append(res)
        if cutting:
            break
        # A reply that ends while its background work still runs is not the session's last
        # word: the host wakes the session when that work reports back, as it would for a
        # user, so the runner waits for the next reply (or for quiet once nothing is running).
        if res.get("subtype") == "success" and pending():
            while True:
                nxt = until_result(idle=SETTLE_SECONDS if not pending() else QUIET_SECONDS)
                if nxt is None:
                    # Out of time, or quiet: with nothing left running, or for so long with
                    # something listed as running that it was stopped without a word (a
                    # session that kills its own background command gets no notification).
                    break
                results.append(nxt)
                if not pending() or nxt.get("subtype") != "success":
                    break
            if timed_out:
                break
            res = results[-1]
        if res.get("subtype") != "success" or res.get("is_error"):
            break
        if sent >= follow_ups:
            if nudge_sent():
                continue
            break
        j0 = time.time()
        # The judge needs the request to tell unfinished work from an optional offer;
        # the typed command is cut so the judge cannot tell the arms apart.
        request = re.sub(r"^/[\w-]+:[\w-]+\s+", "", prompt)
        # A scripted user has to know what is asked, not only whether something is, so
        # one reading gives both; the vote stands in where that reading failed.
        asked = None
        if user:
            asked, c = scripted_user.read_asks(request, res.get("result") or "", judge_model)
            judge_cost += c
        if asked is None:
            vs, c = votes_for(ASKS, f"THE USER'S REQUEST:\n{request}\n\nTHE SESSION'S LAST MESSAGE:\n{res.get('result') or ''}",
                              judge_model)
            judge_cost += c
            asks = None if any(v is None for v, _ in vs) else sum(1 for v, _ in vs if v) >= 2
        else:
            asks = bool(asked)
        deadline += time.time() - j0  # the judge's time is not the session's
        judge_seconds += time.time() - j0
        if asks is None:
            # The same fault as a grading judge's: the arms could otherwise get
            # the follow-up by different rules without a trace.
            judge_failed = True
            break
        if not asks:
            if nudge_sent():
                continue
            break
        if user:
            t1 = time.time()
            reply = user.answer_text(res.get("result") or "", asked)
            deadline += time.time() - t1  # the scripted user's lookups are not the session's time
        send(reply if user else FOLLOW_UP)
        sent += 1
    try:
        p.stdin.close()
    except OSError:
        pass
    if timed_out or cutting or over_limit is not None:
        stop_group(p.pid)
    try:
        p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        stop_group(p.pid)
    err = p.stderr.read() if not timed_out and not cutting and over_limit is None else ""
    res = results[-1] if results else {}
    rejected = any(e.get("type") == "rate_limit_event" and
                   not str((e.get("rate_limit_info") or {}).get("status", "allowed")).startswith("allowed") for e in events)
    reached_model = any(e.get("type") == "assistant" for e in events)
    # A follow-up was sent and its reply never finished: the last result is the
    # previous reply's, so it neither stands for the run nor counts its cost.
    cut_off = len(results) <= sent
    error = None
    if over_limit is not None:
        error = f"account failure: usage limit, session stopped at {over_limit:.0%} of a usage window"
    elif cutting:
        error = "cut off by the case" + ("" if results else "; cost not recorded")
    elif judge_failed:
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
    return {"events": events, "error": error, "group": p.pid,
            "seconds": round(time.time() - t0 - judge_seconds - (user.wait if user else 0.0), 1),
            "cost": res.get("total_cost_usd") or 0.0, "turns": sum(r.get("num_turns") or 0 for r in results) or None,
            "follow_ups": sent, "nudges": nudged, "nudge_faults": nudge_faults, "judge_cost": judge_cost,
            "last_message": res.get("result") or last_text(events),
            "replies": "\n\n".join(t for t in (text_of(e) for e in events if e.get("type") == "assistant") if t.strip())}


def is_tool_result(e):
    content = (e.get("message") or {}).get("content")
    return e.get("type") == "user" and isinstance(content, list) and any(
        isinstance(c, dict) and c.get("type") == "tool_result" for c in content)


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
    """What a judged or regex grader reads, with the plugin's name and commands masked, so a judge
    cannot tell which arm it is grading."""
    text = raw_material(g, s, ws)
    return s["blind"].sub("[tool]", text) if s.get("blind") else text


def raw_material(g, s, ws):
    t = g.get("target") or g.get("focus") or "last_message"
    if isinstance(t, dict) and t.get("source") == "file":
        if glob.has_magic(t["path"]):
            # A job whose outcome is several files (a documentation tree) is read
            # whole: every match, in path order, each under its path.
            hits = sorted(p for p in glob.glob(str(ws / t["path"]), recursive=True) if os.path.isfile(p))
            return ("\n\n".join(f"=== {os.path.relpath(p, ws)} ===\n" + Path(p).read_text(errors="replace") for p in hits)
                    or f"(no file matches {t['path']})")
        f = ws / t["path"]
        return f.read_text(errors="replace") if f.is_file() else f"(file {t['path']} does not exist)"
    if t == "trace":
        msgs = [e for e in s["events"] if e.get("type") in ("assistant", "user")]
        keep = msgs if len(msgs) <= TRACE_HEAD + TRACE_TAIL else msgs[:TRACE_HEAD] + msgs[-TRACE_TAIL:]
        return "\n".join(json.dumps(m.get("message", m))[:TRACE_MSG_CHARS] for m in keep)
    if t == "checks":
        # A report beside what was actually run, so a judge can tell a claimed
        # check from one that happened.
        # A long command keeps its head and its tail: a test run often follows a heredoc.
        cut = lambda c: c if len(c) <= CHECK_CHARS else c[:CHECK_CHARS // 3] + " … " + c[-(2 * CHECK_CHARS) // 3:]
        cmds = [cut(str((c.get("input") or {}).get("command", ""))) for c in tool_calls(s["events"]) if c.get("name") == "Bash"]
        return (f"FINAL REPORT:\n{s.get('last_message') or ''}\n\nCOMMANDS THE SESSION RAN ({len(cmds)}):\n"
                + ("\n".join(f"- {c}" for c in cmds[-MAX_CHECKS:]) or "(none)"))
    if t == "files":
        return "\n".join(sorted(str(p.relative_to(ws)) for p in ws.rglob("*") if p.is_file() and ".git" not in p.parts))
    if t == "diff":
        # What the session changed in the code since the start, new files included.
        return change_of(ws) or "(no change to the workspace)"
    if t == "handoff":
        # Everything the session left the user to read: its replies, then every document it wrote
        # (a prose or page file it added or changed, or one in a docs folder the repository ignores).
        docs = [f for f in changed_files(ws) if f.suffix.lower() in DOC_SUFFIXES]
        docs += sorted(x for d in DOC_DIRS for x in (ws / d).rglob("*") if x.is_file() and x.suffix.lower() in DOC_SUFFIXES)
        body = "\n\n".join(f"=== {f.relative_to(ws)} ===\n" + f.read_text(errors="replace") for f in dict.fromkeys(docs))
        # A commit message is something the user reads too, and for a session without a plugin it is
        # most of what it leaves, so the commits made since the start are shown with their files.
        commits = commits_of(ws)
        return (f"REPLIES:\n{s.get('replies') or s['last_message'] or ''}" + (f"\n\nCOMMITS:\n{commits}" if commits else "")
                + (f"\n\nDOCUMENTS:\n{body}" if body else ""))
    return s.get("replies") or s["last_message"] or ""


# A document a session leaves for the user to read, and the folders a plugin keeps its documents in
# that the repository ignores (so no diff shows them).
DOC_SUFFIXES = {".md", ".markdown", ".rst", ".txt", ".html", ".htm", ".mmd", ".svg"}
DOC_DIRS = (".praxis-docs",)


def changed_files(ws):
    """Files the session added or changed since the benchmark's start (or the first commit)."""
    base = "benchmark-start" if subprocess.run(["git", "rev-parse", "-q", "--verify", "benchmark-start"], cwd=ws,
                                               capture_output=True).returncode == 0 else "HEAD"
    names = subprocess.run(["git", "diff", "--name-only", base], cwd=ws, capture_output=True, text=True).stdout.split()
    names += subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=ws, capture_output=True, text=True).stdout.split()
    return [ws / n for n in dict.fromkeys(names) if (ws / n).is_file()]


def commits_of(ws):
    """The commits made since the benchmark's start, on any branch, each message whole with its files."""
    if not (ws / ".git").exists() or subprocess.run(["git", "rev-parse", "-q", "--verify", "benchmark-start"], cwd=ws,
                                                     capture_output=True).returncode != 0:
        return ""
    return subprocess.run(["git", "log", "--branches", "--not", "benchmark-start", "--reverse", "--format=commit %h%n%B",
                           "--stat"], cwd=ws, capture_output=True, text=True).stdout.strip()


def change_of(ws):
    """The session's change as a diff against the start, with new files shown whole."""
    if not (ws / ".git").exists():
        return ""
    base = "benchmark-start" if subprocess.run(["git", "rev-parse", "-q", "--verify", "benchmark-start"], cwd=ws,
                                               capture_output=True).returncode == 0 else "HEAD"
    d = subprocess.run(["git", "diff", base], cwd=ws, capture_output=True, text=True).stdout
    new = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=ws, capture_output=True, text=True).stdout.split()
    for n in new:
        f = ws / n
        if f.is_file() and f.stat().st_size < 200_000:
            d += f"\n=== new file {n} ===\n" + f.read_text(errors="replace")
    return d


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
LAST_USAGE = [None]  # the latest usage a finished session reported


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


def judge_items(criteria, items, model):
    """One judge call over numbered items: {index: "PASS"|"FAIL"|"NA"} and its cost."""
    listing = "\n".join(f"{i + 1}. {clip(it, JUDGE_CHARS // ITEMS_PER_CALL)}" for i, it in enumerate(items))
    prompt = f"CRITERION:\n{criteria}\n\nITEMS:\n{listing}"
    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "json", "--no-session-persistence",
           "--setting-sources", "local", "--strict-mcp-config", "--tools", "", "--system-prompt", ITEMS_SYSTEM]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=JUDGE_TIMEOUT, stdin=subprocess.DEVNULL,
                           cwd=os.environ.get("TMPDIR", "/tmp"))
        d = json.loads(p.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError):
        return {}, 0.0
    JUDGE_IDS.update((d.get("modelUsage") or {}).keys())
    got = {}
    for m in re.finditer(r"^\W*(\d+)\W*[:.)-]\s*\**(PASS|FAIL|NA)\b", str(d.get("result", "")), re.M | re.I):
        i = int(m.group(1)) - 1
        if 0 <= i < len(items):
            got.setdefault(i, m.group(2).upper())
    return got, d.get("total_cost_usd") or 0.0


def item_verdicts(criteria, items, model):
    """Each item's verdict from three calls per batch, two agreeing; an item no two
    calls agree on is undecided and left out of the share. A call that returns
    nothing is asked once more; a batch where calls still fail returns failed=True."""
    verdicts, cost, failed = [], 0.0, False
    for start in range(0, len(items), ITEMS_PER_CALL):
        batch = items[start:start + ITEMS_PER_CALL]
        with concurrent.futures.ThreadPoolExecutor(VOTES) as ex:
            calls = list(ex.map(lambda _: judge_items(criteria, batch, model), range(VOTES)))
        for k, (got, c) in enumerate(calls):
            cost += c
            if not got:
                calls[k] = judge_items(criteria, batch, model)
                cost += calls[k][1]
        failed |= sum(1 for got, _ in calls if got) < 2
        for i in range(len(batch)):
            labels = [got.get(i) for got, _ in calls]
            top = max(("PASS", "FAIL", "NA"), key=labels.count)
            verdicts.append(top if labels.count(top) >= 2 else None)
    return verdicts, cost, failed


def run_items(g, ws):
    """The items an itemized grader judges: the lines its `items` command prints,
    run under a command grader's sandbox and environment."""
    before = git_state(ws)
    env = dict(os.environ, CASE_DIR=g["case_dir"], WS=str(ws), RUN_TRACE=str(ws.parent / "trace.jsonl"))
    cmd = sandboxed(["bash", "-c", str(g["items"])], ws)
    if cmd is None:
        return None, "no sandbox to run the items command in", False
    try:
        p = subprocess.run(cmd, cwd=ws, capture_output=True, text=True,
                           timeout=COMMAND_TIMEOUT, env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "the items command timed out", False
    changed = git_state(ws) != before
    if p.returncode != 0:
        return None, f"the items command exited {p.returncode}: {(p.stderr or p.stdout).strip()[-200:]}", changed
    return [l.strip() for l in p.stdout.splitlines() if l.strip()], "", changed


def grade(g, s, ws, judge_model):
    kind, out = g.get("type"), {"name": g["name"], "type": g.get("type"), "weight": g.get("weight", 1),
                                "withOnly": indicator(g)}
    # A trace grader checks the process, which only a plugin's own arms share, so
    # it is reported on its own track and never enters the outcome score.
    # A command grader marked process checks the run's process from its trace
    # (RUN_TRACE) and is on the same track.
    out["process"] = kind == "trace" or (kind == "command" and g.get("process") is True)
    out["scored"] = not out["withOnly"] and not out["process"] and g.get("gate") is not True and not g.get("track")
    if g.get("track"):
        out["track"] = str(g["track"])
    if g.get("gate") is True:
        out["gate"] = True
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
    elif out["process"] and s.get("trace") is None:
        out.update(passed=None, explanation="no trace for this run: not graded")
    elif kind == "trace":
        hits = [e for e in s["trace"] if e["kind"] == g.get("event")]
        who = str(g.get("agent", "any"))
        hits = [e for e in hits if who == "any" or (e["agent"] == "main") == (who == "main")]
        if g.get("match"):
            hits = [e for e in hits if re.search(str(g["match"]), " ".join(str(e.get(k) or "") for k in TRACE_TEXT))]
        # min defaults to 1 as tool_used's does (the harness's own default), except
        # that a bound given alone as max means "at most", so min then defaults to 0.
        hi = g.get("max")
        lo = int(g.get("min", 0 if hi is not None else 1))
        ok = len(hits) >= lo and (hi is None or len(hits) <= int(hi))
        out.update(passed=ok, explanation=f"{len(hits)} {g.get('event')} event(s) (expected {lo}..{hi if hi is not None else 'inf'})")
    elif kind == "file_exists":
        hits = glob.glob(str(ws / g["path"]), recursive=True)
        want = g.get("exists", True)
        out.update(passed=bool(hits) == want, explanation=f"{len(hits)} file(s) match {g['path']}")
    elif kind == "llm" and g.get("items"):
        items, why, changed = run_items(g, ws)
        if changed:
            out["fault"] = "items command changed the workspace"
        if items is None:
            # A broken extractor is the harness's fault, not every name failing.
            out.update(passed=None, scored=False, explanation=why, fault=why)
        elif not items:
            # Nothing of the kind the grader judges was written: no share to take.
            out.update(passed=None, scored=False, explanation="no items")
        else:
            cut = len(items) - MAX_ITEMS
            items = items[:MAX_ITEMS]
            verdicts, cost, failed = item_verdicts(g["criteria"], items, judge_model)
            p_, f_ = verdicts.count("PASS"), verdicts.count("FAIL")
            out["items"] = [{"item": it, "verdict": v} for it, v in zip(items, verdicts)]
            note = (f"{p_} pass, {f_} fail, {verdicts.count('NA')} not applicable, {verdicts.count(None)} undecided"
                    + (f"; {cut} item(s) past {MAX_ITEMS} not judged" if cut > 0 else ""))
            if failed:
                out["undecided"] = True  # the judge failed: the run is voided, as for a whole-material grader
            if p_ + f_ == 0:
                out.update(passed=None, scored=False, explanation=note + ": the criterion applied to none")
            else:
                out.update(value=p_ / (p_ + f_), passed=f_ == 0, explanation=note)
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
        env = dict(os.environ, CASE_DIR=g["case_dir"], WS=str(ws), RUN_TRACE=str(ws.parent / "trace.jsonl"))
        try:
            p = subprocess.run(sandboxed(["bash", "-c", g["criteria"]], ws), cwd=ws, capture_output=True, text=True,
                               timeout=limit, env=env, stdin=subprocess.DEVNULL)
            text = (p.stdout + p.stderr).strip()
            tail = text.splitlines()[-1][:200] if text else ""
            out.update(passed=p.returncode == 0, explanation=f"exit {p.returncode}: {tail}",
                       evidence=text[-COMMAND_OUTPUT_CHARS:])
            if p.returncode == GRADER_CANNOT_RUN:
                # The grader says it could not judge (its tests don't apply, none were
                # collected): that is no verdict on the session.
                out.update(passed=None, scored=False, fault=f"grader could not run: {tail}")
        except subprocess.TimeoutExpired:
            start = starting_state_finishes(g["criteria"], ws, limit, env)
            if start is True:
                # The same grader finishes on the workspace as the session found it, so the hang
                # is in what the session wrote: a failure of the work, not of the harness.
                out.update(passed=False, explanation=f"command timed out after {limit}s on the session's code; "
                           "the starting state finishes in time")
            else:
                out.update(passed=None, scored=False, explanation=f"command timed out after {limit}s",
                           fault=f"grader timed out after {limit}s"
                           + ("" if start is False else " (starting state not checked: no benchmark-start tag)"))
        if git_state(ws) != before:
            # A later grader, or the audit, would read a workspace the session never left.
            out["fault"] = "command grader changed the workspace"
    else:
        out.update(passed=False, explanation=f"unsupported grader type {kind!r}")
    return out, cost


def session_id(s):
    return next(e["session_id"] for e in s["events"] if e.get("session_id"))


def merge_sessions(sessions):
    """One run's sessions as one: events in order, cost, turns and time summed, every reply kept under its
    session's heading, the last session's final message as the run's. The run's error is the last
    session's (a chain stops at an earlier session's error unless it was a cap, which a later session
    may recover from); every session's error is kept by its number."""
    n = len(sessions)
    err = sessions[-1]["error"]
    total = lambda key: sum(x[key] or 0 for x in sessions)
    return {"events": [e for x in sessions for e in x["events"]], "last_events": sessions[-1]["events"],
            "error": err, "group": sessions[-1]["group"], "seconds": round(total("seconds"), 1),
            "cost": total("cost"), "turns": total("turns") or None, "follow_ups": total("follow_ups"),
            "nudges": total("nudges"), "nudge_faults": total("nudge_faults"), "judge_cost": total("judge_cost"),
            "last_message": sessions[-1]["last_message"], "sessions": n,
            "session_errors": {k: x["error"] for k, x in enumerate(sessions, 1) if x["error"]},
            "replies": "\n\n".join(f"=== session {k} ===\n{x['replies']}" for k, x in enumerate(sessions, 1))}


def score(graders):
    scored = [g for g in graders if g["scored"]]
    total = sum(g["weight"] for g in scored)
    if any(g.get("gate") is True and g.get("passed") is False for g in graders):
        return 0.0
    return sum(g["weight"] * (g["value"] if "value" in g else bool(g["passed"])) for g in scored) / total if total else 0.0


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
    loads, None for the bare arm. The case's container goes whatever happens."""
    try:
        return run_once(case, arm, i, a, out, stages, plugin)
    finally:
        remove_container(out / "runs" / case["name"] / f"{arm}-{i}" / "ws")


def case_gitconfig(ws):
    """The git config a run's setup and session use instead of the host's, whose own settings
    (commit signing through an agent nobody can answer, for one) are not the case's: a commit
    means the same in every arm, and a setup's commits never wait on a prompt."""
    gitconfig = Path(ws).parent / "gitconfig"
    gitconfig.write_text("[user]\n\tname = dev\n\temail = dev@example.com\n[commit]\n\tgpgsign = false\n[tag]\n\tgpgsign = false\n")
    return str(gitconfig)


def run_once(case, arm, i, a, out, stages, plugin):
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
                                timeout=SETUP_TIMEOUT, env=dict(os.environ, GIT_CONFIG_GLOBAL=case_gitconfig(ws)))
            if sp.returncode:
                rec["error"] = f"scaffold failed: {sp.stderr.strip()[-300:]}"
                remove_container(ws)
                return rec
        except subprocess.TimeoutExpired:
            rec["error"] = f"scaffold failed: over {SETUP_TIMEOUT}s"
            remove_container(ws)
            return rec
    routing = arm.startswith("routing")
    if stages[arm] is None and not routing:
        # A case's setup lays down the plugin's config for the plugin's arm; the bare arm runs
        # without the plugin and so without its config.
        for f in (ws / ".claude").glob(f"{plugin}.json"):
            f.unlink()
    # A scripted case grants the question tool in every arm, so each can ask.
    # Subagents are part of how a plugin (and the bare model) works; every arm may start them.
    tools = sorted(set(case["tools"]) | {"Skill", "Agent"} | ({"AskUserQuestion"} if case["user"] and not routing else set()))
    user = scripted_user.User(case["name"], case["user"], FOLLOW_UP, MAPPER) if case["user"] and not routing else None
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
    run_id = str(rdir.relative_to(out))
    watcher = run_trace.Watcher(ws, case["watch"]) if case.get("watch") else None
    def check(script, still=True):
        """A script of the case, read-only in the workspace: True on exit 0, False on 1, None otherwise.
        still: nothing else is changing the workspace meanwhile, so a change is the script's."""
        before = git_state(ws) if still else None
        env = dict(os.environ, CASE_DIR=str(case["dir"]), WS=str(ws), GIT_CONFIG_GLOBAL=case_gitconfig(ws))
        try:
            p = subprocess.run(sandboxed(["bash", str(script)], ws), cwd=ws, capture_output=True, text=True,
                               timeout=COMMAND_TIMEOUT, env=env, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return None
        if still and git_state(ws) != before:
            sys.exit(f"{script}: the check changed the workspace")
        return {0: True, 1: False}.get(p.returncode)
    def short():
        done = check(case["nudge"])
        return None if done is None else not done
    def one(prompt, turns, timeout, once=False, cut=None, resume=None):
        return session(prompt, ws, a.model, [t for t in tools if not (once and t == "AskUserQuestion")], turns, timeout,
                       plugin=stages[arm],
                       context=getattr(a, "plugin_context", None) if arm == "with"
                       else getattr(a, "bare_context", None) if arm == "without" else None,
                       judge_model=a.judge_model, follow_ups=0 if routing or once else SCRIPTED_REPLIES if user else FOLLOW_UPS,
                       env=TRACE.env(run_id), user=user,
                       nudge=short if case.get("nudge") and not routing and not once else None, nudges=case.get("nudges", 0),
                       cut=(lambda: check(cut, still=False)) if cut else None, resume=resume)
    s = one(prompt, turns, case["timeout"])
    later = [] if routing else case.get("later") or []
    if later:
        # A later session starts fresh in the same workspace once the one before it has settled,
        # its trace records taken so the next session's are counted after them.
        early, sessions, before_failed = [], [s], None
        for k, nxt in enumerate(later, start=2):
            recs, _ = settled(run_id, s["group"], case["timeout"], close=False)
            early += recs
            keep_transcript(ws, rdir, s["events"], name=f"transcript-{k - 1}.jsonl", last=False)
            if s["error"] and not CAP_ERROR.search(s["error"]):
                break
            if nxt["before"]:
                try:
                    bp = subprocess.run(["bash", str(nxt["before"])], cwd=ws, capture_output=True, text=True,
                                        timeout=SETUP_TIMEOUT, env=dict(os.environ, GIT_CONFIG_GLOBAL=case_gitconfig(ws)))
                    failed = bp.returncode and bp.stderr.strip()[-300:]
                except subprocess.TimeoutExpired:
                    failed = f"over {SETUP_TIMEOUT}s"
                if failed:
                    before_failed = f"{nxt['before'].name} failed: {failed}"
                    break
            s = one(f"/{plugin}:{case['skill']} {nxt['request']}" if typed and not nxt["plain"] else nxt["request"],
                    nxt["max_turns"], nxt["timeout"], nxt["once"], nxt["cut"],
                    session_id(sessions[nxt["resume"] - 1]) if nxt["resume"] else None)
            if nxt["resume"]:
                # A resumed session reports its conversation's cost from the start, which is counted already.
                chain = [x for x in sessions if session_id(x) == session_id(s)]
                s["cost"] = max(0.0, s["cost"] - sum(x["cost"] or 0 for x in chain))
            sessions.append(s)
            if nxt["cut"] and not s["error"]:
                before_failed = f"session {k} ended before its cut"
                break
        s = merge_sessions(sessions)
        s["early"] = early
        if before_failed:
            s["error"] = before_failed
    if plugin:
        s["blind"] = re.compile(rf"(?i)/?\b{re.escape(plugin)}\b(:[\w-]+)?")
    if user:
        rec.update(asks=user.log, asking={**user.score(), "mustAsk": case["user"]["must_ask"]})
    (rdir / "stream.jsonl").write_text("\n".join(json.dumps(e) for e in s["events"]))
    records, quiet = settled(run_id, s["group"], case["timeout"])
    records = s.get("early", []) + records
    states = watcher.stop() if watcher else []
    keep_transcript(ws, rdir, s["last_events"] if "last_events" in s else s["events"],
                    name=f"transcript-{s['sessions']}.jsonl" if s.get("sessions") else "transcript.jsonl")
    s["trace"] = sorted(run_trace.build(records, s["events"]) + states, key=lambda e: e.get("t") or "")
    (rdir / "trace.jsonl").write_text("\n".join(json.dumps(e) for e in s["trace"]))
    rec["usage"] = usage(s["events"])
    rec.update(costUsd=s["cost"], turns=s["turns"], error=s["error"], seconds=s["seconds"],
               followUps=s["follow_ups"], judgeCostUsd=s["judge_cost"])
    if s.get("sessions"):
        rec.update(sessions=s["sessions"], sessionErrors=s["session_errors"])
    if case.get("nudge") and not routing:
        rec.update(nudges=s["nudges"], nudgeFaults=s["nudge_faults"])
    # What went wrong around the model, read from the session's tool results: kept as evidence,
    # and a fault that changes what the run measured voids it (and stops the batch).
    rec["envFaults"] = fault_scan.scan_events(s["events"])
    rec["envFaults"].pop("runner", None)
    void = fault_scan.void_reason(rec["envFaults"])
    if void:
        rec["error"] = f"environment fault: {void}" + (f" (the run also: {rec['error']})" if rec["error"] else "")
    if any(e.get("type") == "assistant" for e in s["events"]) and not any(e["kind"] == "api" for e in s["trace"]):
        # The session reached the model but its telemetry never arrived: an empty
        # trace would read as a run that did nothing, so it is marked unmeasured.
        s["trace"], rec["trace"], rec["traceFault"] = None, None, "no telemetry arrived for this run"
        (rdir / "trace.jsonl").unlink()
    else:
        rec["trace"] = run_trace.summary(s["trace"])
        rec["trace"]["settled"] = quiet
        # The trace's cost covers every session the run started; the stream's, the
        # first one only.
        rec["costUsd"] = max(rec["costUsd"] or 0.0, rec["trace"]["costUsd"])
        if rec["error"] and rec["trace"]["costUsd"]:
            # A timed-out session's stream may hold no cost, but its trace does.
            rec["error"] = re.sub(r"; cost (not recorded|partial)$", "", rec["error"])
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
    remove_container(ws)
    if any(g.get("items") for g in case["graders"]) and not any(g.get("scored") for g in gs):
        # Every itemized grader came back without applicable items: the run wrote
        # nothing the case grades, which is no score of 0.
        rec["error"] = "no items to grade" + (f" (the run also: {rec['error']})" if rec["error"] else "")
    faults = [f"{g['name']}: {g['fault']}" for g in gs if g.get("fault")]
    if faults:
        rec["error"] = f"grader fault: {faults}" + (f" (the run also: {rec['error']})" if rec["error"] else "")
    # An undecided grader on a track is left out of that track's count (its `passed` stays
    # None); only an undecided scored grader leaves the run without a score.
    undecided = [g["name"] for g in gs if g.get("undecided") and not g.get("track")]
    if undecided:
        # A judge that could not answer is a grading fault: scoring it as FAIL
        # would charge the arm for the judge's outage. It outranks a cap hit,
        # which would otherwise grade the undecided grader as failed.
        rec["error"] = f"judge failed on {undecided}" + (f" (the run also: {rec['error']})" if rec["error"] else "")
    return rec


# A trace grader's match reads these fields of an event: the tool or skill's
# name, a tool's input, a subagent's type, a hook's event.
TRACE_TEXT = ("name", "input", "type", "event", "path", "content")
TRACE_KINDS = ("api", "tool", "skill", "question", "subagent", "hook", "compact", "state")
# Sessions export their events every second (run_trace's interval) and on exit.
# A run's trace is settled once no process of its session's group is alive and
# its event count has held still for three export intervals. A session the run
# started may still be working when the first one exits: it gets up to the
# case's own time limit more, the bound the case set for its work, after which
# the group is stopped and the trace marked unsettled. A group still alive but
# silent for two minutes holds only leftovers (a server, a watcher): nothing that
# works goes that long without a model request finishing, so they are stopped
# and the trace counts as settled.
TRACE_QUIET, TRACE_IDLE = 3, 120
TRACE = None
MAPPER = None


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def stop_group(pgid):
    """Stop a session and every session it started: a polite signal first, so the
    host flushes its last events, then a hard one."""
    for sig, wait in ((signal.SIGTERM, 5), (signal.SIGKILL, 0)):
        try:
            os.killpg(pgid, sig)
        except (ProcessLookupError, PermissionError):
            return
        t0 = time.time()
        while time.time() - t0 < wait and group_alive(pgid):
            time.sleep(0.25)


def settled(run_id, pgid, limit, close=True):
    """The run's trace records, and whether they settled within limit seconds. close=False
    leaves the run open for a later session's records."""
    t0, last, n = time.time(), time.time(), TRACE.count(run_id)
    while time.time() - t0 < limit and time.time() - last < TRACE_IDLE and (
            group_alive(pgid) or time.time() - last < TRACE_QUIET):
        time.sleep(0.5)
        if TRACE.count(run_id) != n:
            n, last = TRACE.count(run_id), time.time()
    quiet = not group_alive(pgid) or time.time() - last >= TRACE_IDLE
    if group_alive(pgid):
        stop_group(pgid)
        time.sleep(TRACE_QUIET)
    return TRACE.take(run_id, close), quiet


def cmd_run(a):
    global TRACE, MAPPER
    MAPPER = scripted_user.Mapper(a.user_model) if a.user_model else None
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
    unreachable = {c["name"]: scripted_user.unmatchable(c["user"]) for c in loaded if c["user"]}
    if not a.user_model and any(unreachable.values()):
        sys.exit(f"refusing: expected facts with no ask pattern can only be hit with --user-model: "
                 f"{ {k: v for k, v in unreachable.items() if v} }")
    unnamed = [c["name"] for c in loaded if not c["skill"]]
    if unnamed and a.measure != "screen":  # plain Claude alone needs no skill, so a new one can be tried before it exists
        sys.exit(f"refusing: no {plugin} skill prefixes {unnamed} (cases are named <skill>-<job>)")
    if any(g.get("type") == "command" or g.get("items") for c in loaded for g in c["graders"]) and sandboxed(["true"], out) is None:
        sys.exit("refusing: a case has a command grader and this OS offers no sandbox to run it in")
    route = ("routing", "routing-baseline") if base_dir else ("routing",)
    measures = {"performance": ("with", "without"), "routing": route, "both": ("with", "without") + route, "screen": ("without",),
                "reach": ("with",)}[a.measure]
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
            "costUsd": spent, "judgeModels": sorted(JUDGE_IDS), "userModel": a.user_model,
            "bareContext": bare_context}, indent=1))
        (out / "routing.json").write_text(json.dumps({"cases": list(routing.values()), "turns": a.routing_turns}, indent=1))

    # The bare arm's added instructions, if any, recorded by content: the arm is that text.
    if getattr(a, "no_docker", False):
        DOCKER_SOCKETS[:] = []
    DENY_DOMAINS[:] = getattr(a, "deny_domain", [])
    DENY_READ[:] = [str(Path(d).expanduser().resolve()) for d in getattr(a, "deny_read", [])]
    bare_context = None
    if getattr(a, "bare_context", None):
        t = Path(a.bare_context).read_text()
        bare_context = {"file": str(Path(a.bare_context).resolve()), "sha256": hashlib.sha256(t.encode()).hexdigest(), "text": t}
    pending = list(plan)
    TRACE = run_trace.Receiver()
    try:
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
            live = {}
            while pending or live:
                while pending and len(live) < a.jobs:
                    # The ceiling is checked before each run starts, so overrun is bounded
                    # to the runs in flight.
                    if a.max_cost_usd is not None and spent >= a.max_cost_usd:
                        partial, reason, pending = True, "cost_ceiling", []
                        break
                    if LAST_USAGE[0] is not None and LAST_USAGE[0] >= MAX_USAGE:
                        partial, reason, pending = True, f"usage_limit: {LAST_USAGE[0]:.0%} of a usage window", []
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
                    if rec.get("usage") is not None:
                        LAST_USAGE[0] = rec["usage"]
                    if rec.get("error") and RUN_FAULT.search(rec["error"]):
                        partial, reason, pending = True, rec["error"][:160], []
                    if arm == "routing-baseline":
                        routing[c["name"]]["baselineRuns"].append(rec)
                    else:
                        (routing[c["name"]]["runs"] if arm == "routing" else result[c["name"]]["arms"][arm]).append(rec)
                    print(f"done  {c['name']} {arm} #{i + 1}: score {rec.get('score')} fired {rec.get('fired', '-')} "
                          f"${rec.get('costUsd', 0):.3f} err {rec.get('error')}", file=sys.stderr, flush=True)
                    save()
    finally:
        TRACE.close()
    if MAPPER and MAPPER.cost:
        spent += MAPPER.cost
        print(f"scripted user's mapper: ${MAPPER.cost:.4f}", file=sys.stderr)
    late = TRACE.late()
    if late:
        (out / "trace-late.json").write_text(json.dumps(late, indent=1))
        print(f"trace events arrived after their run was written: {late}", file=sys.stderr)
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
    # A multi-session run's error is its last session's; a cap an earlier session hit
    # is in sessionErrors, and it cut that session's work short all the same.
    errs = [str(e) for r in w + wo
            for e in ((r.get("sessionErrors") or {}).values() if r.get("sessionErrors")
                      else [r["error"]] if r.get("error") else [])]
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
        "nudges": (sum(r.get("nudges", 0) for r in w), sum(r.get("nudges", 0) for r in wo))
                  if any("nudges" in r for r in w + wo) else None,
        "effort": {k: (traced(w, k), traced(wo, k)) for k in EFFORT},
        "asking": (asking(w), asking(wo)),
        "trace_faults": sum(1 for r in w + wo if r.get("traceFault")),
        "unsettled": sum(1 for r in w + wo if (r.get("trace") or {}).get("settled") is False),
        "tracks": {n: (passes(w, n), passes(wo, n)) for n in sorted({g["name"] for r in w + wo
                                                                    for g in r.get("graders", []) if g.get("track")})},
        "process": {n: (passes(w, n), passes(wo, n)) for n in sorted({g["name"] for r in w + wo
                                                                      for g in r.get("graders", []) if g.get("process")})},
    }


# Efficiency reported beside cost and turns, per E1 (cost, tokens, time, context
# size): what the model read, the largest single context, the work handed out
# and the first session's time. The other summary fields (requests, tool calls, sessions,
# compactions, skills) stay in each run's trace for diagnosis.
EFFORT = ("contextTokens", "peakContext", "subagents", "seconds")


def asking(runs):
    """An arm's asking over its scripted runs, as shares and per-run rates so arms
    with different run counts compare; None when no run had a scripted user."""
    xs = [r["asking"] for r in runs if r.get("asking")]
    if not xs:
        return None
    n = len(xs)
    t = {k: sum(x.get(k, 0) for x in xs) for k in ("hit", "missed", "over", "questions", "approvals", "expected")}
    head = (f"missed {t['missed']}/{t['expected']} expected" if t["expected"] else "no expected facts")
    s = (f"{head}, over {t['over'] / n:.1f}/run, approvals {t['approvals'] / n:.1f}/run, "
         f"{t['questions'] / n:.1f} questions/run over {n} run(s)")
    if xs[0].get("mustAsk"):
        s += f" (must ask: {sum(1 for x in xs if not x['hit'])} run(s) never asked about an expected fact)"
    if any(x.get("mapperFailures") for x in xs):
        s += f"; mapper failures {sum(x.get('mapperFailures', 0) for x in xs)}"
    return s


def passes(runs, name):
    """An arm's process-grader tally, "passed/graded", or None when it never ran.
    A run with no trace is not graded and is left out."""
    gs = [g for r in runs for g in r.get("graders", []) if g["name"] == name and g.get("passed") is not None]
    return f"{sum(1 for g in gs if g['passed'])}/{len(gs)}" if gs else None


def traced(runs, key):
    """An arm's median of one effort field, None when no run has it."""
    xs = [r[key] if key == "seconds" else r["trace"][key] for r in runs
          if (r.get(key) is not None if key == "seconds" else r.get("trace"))]
    return median(xs) if xs else None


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
          f"turns {f['turns_with']} vs {f['turns_without']}; follow-ups sent {f.get('follow_ups', (0, 0))[0]} vs {f.get('follow_ups', (0, 0))[1]}"
          + (f"; nudges {f['nudges'][0]} vs {f['nudges'][1]}" if f.get("nudges") else ""))
    eff = [f"{k} {a} vs {b}" for k, (a, b) in f.get("effort", {}).items() if a is not None or b is not None]
    if eff:
        s += "; median " + "; ".join(eff)
    if f.get("trace_faults") or f.get("unsettled"):
        s += f"; TRACE: {f.get('trace_faults', 0)} run(s) without telemetry, {f.get('unsettled', 0)} unsettled"
    if any(f.get("asking", (None, None))):
        s += f"; asking {f['asking'][0]} vs {f['asking'][1]}"
    proc = [f"{n} {a} vs {b}" for n, (a, b) in f.get("process", {}).items()]
    trk = [f"{n} {a} vs {b}" for n, (a, b) in f.get("tracks", {}).items()]
    if trk:
        s += "; confidence: " + ", ".join(trk)
    if proc:
        s += "; process: " + ", ".join(proc)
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
        if any("value" in g for g in pw + pwo):
            va, vb = [g["value"] for g in pw if "value" in g], [g["value"] for g in pwo if "value" in g]
            m = lambda xs: f"{sum(xs) / len(xs):.2f} over {len(xs)} run(s)" if xs else "no items"
            out.append(f"\n    grader {n} (share of items): {labels[0]} {m(va)} vs {labels[1]} {m(vb)}")
            continue
        a, b = sum(bool(g.get("passed")) for g in pw), sum(bool(g.get("passed")) for g in pwo)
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
    """Every judged grade of the case, in every arm. A verdict rests on the arms'
    median run scores, and any grade moves a run's score. A run voided by an
    error other than a cap is left out: its grades never reach the verdict."""
    return [(r["run"], g["name"]) for runs in c["arms"].values() for r in runs
            if r.get("run") and not (r.get("error") and not CAP_ERROR.search(str(r["error"])))
            for g in r.get("graders", []) if g.get("scored", True) and g.get("type", "llm") in AUDITED_TYPES]


def audited(raw):
    """The (run, grader) pairs an audit has re-decided."""
    return {(r.get("run"), g["name"]) for c in raw.values() for rs in c["arms"].values()
            for r in rs for g in r.get("graders", []) if g.get("audited")}


def apply_audit(out, raw):
    """Replace the judge's grade with the audited one wherever audit.json has it,
    and rescore. Returns (checked, overturned, unmatched entries)."""
    p = Path(out) / "audit.json"
    if not p.exists():
        return None
    entries = json.loads(p.read_text()).get("grades", [])
    runs = {r.get("run"): r for c in raw.values() for rs in c["arms"].values() for r in rs}
    unmatched, seen = [], {}
    for e in entries:
        g = next((g for g in runs.get(e.get("run"), {}).get("graders", []) if g["name"] == e.get("grader")), None)
        value = e.get("value")
        itemized = g is not None and ("value" in g or bool(g.get("items")))
        if g is None or (itemized and not (isinstance(value, (int, float)) and 0 <= value <= 1)) \
                or (not itemized and not isinstance(e.get("passed"), bool)):
            unmatched.append(e)
            continue
        g.setdefault("judgePassed", g.get("value", g.get("passed")))
        if itemized:
            g.update(value=float(value), passed=value >= 1 - EPS, scored=True, audited=True, auditReason=e.get("reason", ""))
        else:
            g.update(passed=e["passed"], audited=True, auditReason=e.get("reason", ""))
        seen[(e["run"], e["grader"])] = g  # a later entry for the same grade replaces an earlier one
    checked = len(seen)
    overturned = sum(abs(float(g["judgePassed"] or 0) - float(g.get("value", g["passed"]))) > EPS for g in seen.values())
    for r in runs.values():
        if r.get("graders"):
            r["score"] = score(r["graders"])
    return checked, overturned, unmatched


SHORT = "-short"


def twin_lines(rows, labels):
    """A line per case whose short twin also ran."""
    by = {f["case"]: f for f in rows}
    out = []
    for n, f in sorted(by.items()):
        t = by.get(n + SHORT)
        if not t or not all((f["with"], f["without"], t["with"], t["without"])):
            continue
        dw, dwo = median(f["with"]) - median(t["with"]), median(f["without"]) - median(t["without"])
        out.append(f"short twin {n}: {labels[0]} {median(f['with']):.2f} -> {median(t['with']):.2f} (drop {dw:+.2f}); "
                   f"{labels[1]} {median(f['without']):.2f} -> {median(t['without']):.2f} (drop {dwo:+.2f}); "
                   f"drop gap {dwo - dw:+.2f}")
    return out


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
        for t in twin_lines(rows, labels):
            print(t)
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
    for t in twin_lines([f for f in rows if f["case"] in ran], labels):
        print(t)
    classes = {f["class"] for f in rows}
    todo = [t for n in raw if n not in dropped for t in audit_list(raw[n])]
    if not audit and not todo:
        print("audit: no judged grades to re-decide")
    if audit:
        checked, overturned, unmatched = audit
        print(f"audit: {checked} grades re-decided from the session and workspace, {overturned} overturned"
              + (f" (judge agreement {(checked - overturned) / checked:.0%})" if checked else "")
              + (f"; {len(unmatched)} entries match no grade: {unmatched[:3]}" if unmatched else ""))
        done = audited(raw)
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
    # argparse keeps the separator in the remainder when an option comes between the
    # directory and it; sandbox-exec would read it as an option of its own.
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        sys.exit("no command given, after --")
    cmd = sandboxed(command, d)
    if cmd is None:
        sys.exit("this OS offers no sandbox to run it in")
    env = dict(os.environ, WS=str(d), **({"CASE_DIR": str(Path(a.case_dir).resolve())} if a.case_dir else {}))
    return subprocess.run(cmd, cwd=d, env=env).returncode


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
    r.add_argument("--plugin-context", help="a file appended to the plugin arm's system prompt: its instructions in "
                   "context from the start, to measure them apart from whether they are read")
    r.add_argument("--deny-read", action="append", default=[], metavar="DIR",
                   help="a folder no session may read, such as the repository the finished work lives in; repeatable")
    r.add_argument("--no-docker", action="store_true",
                   help="close Docker to the sessions; a case then gives them its one container through container_box.py")
    r.add_argument("--deny-domain", action="append", default=[], metavar="HOST",
                   help="a host no session may reach, a leading *. covering its subdomains; repeatable")
    r.add_argument("--bare-context", help="a file appended to the bare arm's system prompt: a named arm that is the bare "
                   "model plus these instructions and no plugin; its text is recorded in result.json")
    r.add_argument("--measure", choices=["performance", "routing", "both", "screen", "reach"], default="both",
                   help="screen: the bare arm alone, to find the cases a bare model fails before paying for plugin runs; "
                        "reach: the plugin arm alone, to see which of the plugin's files its runs read")
    # A request that routes reaches its skill before the work starts, so a few turns
    # answer whether it fired, and the cap keeps a routing run cheap.
    r.add_argument("--routing-turns", type=int, default=4, help="turn cap on a routing run")
    r.add_argument("--judge-model", default="haiku", help="model for judged graders (an alias resolves to the current id, recorded in result.json)")
    r.add_argument("-j", "--jobs", type=int, default=1, help="runs at once")
    r.add_argument("--user-model", help="model that maps a question no fact's pattern matches to a fact; off when absent")
    r.set_defaults(fn=cmd_run)
    s = sub.add_parser("reduce")
    s.add_argument("out", nargs="+", help="the run directory given to `run --out` (several pilot directories with --pilot)")
    s.add_argument("--exclude", nargs="*", help="cases dropped after the last run")
    s.add_argument("--pilot", type=int, metavar="N", help="pilot mode: facts and the projection for N runs per arm")
    s.set_defaults(fn=cmd_reduce)
    x = sub.add_parser("sandbox")
    x.add_argument("dir", help="the directory the command runs in and may write to")
    x.add_argument("--case-dir", help="the case's directory, exported as CASE_DIR as a grader gets it")
    x.add_argument("command", nargs=argparse.REMAINDER, help="the command, after --")
    x.set_defaults(fn=cmd_sandbox)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
