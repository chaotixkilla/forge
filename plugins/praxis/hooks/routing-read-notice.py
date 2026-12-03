#!/usr/bin/env python3
"""praxis PostToolUse hook: routing read notice.

Routing matches a request that names a review request from its metadata alone, holding the
description back, since the reviewing act keeps the author's rationale from its first steps.
In a project set up for praxis, after this session has invoked the work skill and while it
runs no act yet (no readable marker at .claude/praxis/acts/<session-id>.json in the
repository's main checkout, or one that names no act), this adds a note for the model when
a tool call read a review request's description: a GitHub CLI pull-request view, list or search that
prints or names the body or comments, a pull-request or issue API read that returns it, or a GitHub MCP server's
pull-request read. The note says the description reached this context before the act
opened, so a reviewing act runs its first steps isolated. Failure posture: it warns and
never blocks, because the read has already happened and blocking a wrong match would stop
legitimate work; on any error, and when the event names no usable session id, it stays
silent.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSION = re.compile(r"^[A-Za-z0-9_-]+$")
# The GitHub transports the vcs adapter reads a pull request through: the CLI, its API passthrough
# and an MCP server. Naming them here, outside the adapter, is deliberate: a hook can only recognise
# a read by its tool. Accepted on record, maintainer, 2026-12-03.
PR_VIEW = re.compile(r"(^|[;&|(]\s*|\s)gh\s+pr\s+view\b([^;&|]*)")
PR_LIST = re.compile(r"(^|[;&|(]\s*|\s)gh\s+(pr\s+list|search\s+prs)\b([^;&|]*)")
API_PR = re.compile(r"(^|[;&|(]\s*|\s)gh\s+api\b([^;&|]*)")
MCP_PR_READ = re.compile(r"^mcp__.*github.*__(get_pull_request|pull_request_read)$", re.I)
NOTE = ("A review request's description or comments reached this context before this session's act opened "
        "(routing matches a review request from its metadata alone, with the description held back). "
        "If the act is reviewing and this is the request it reviews, its steps 1 to 4 run isolated, as its "
        "\"Rationale last\" section says for a description read before the act; say so in the proposal. While "
        "routing, read no further description or comments.")


def state_root(start):
    """Where praxis keeps this project's config and act markers (init's write-and-validate): the parent
    of the repository's git folder when that is named .git, so every worktree shares them. start itself
    outside a repository, when git's folder has another name, or when only start holds a config. None
    when git doesn't answer within five seconds, so the caller stays silent rather than read the wrong
    place."""
    try:
        done = subprocess.run(["git", "-C", start, "rev-parse", "--git-common-dir"],
                              capture_output=True, text=True, timeout=5)
    except subprocess.TimeoutExpired:
        return None
    except (OSError, subprocess.SubprocessError):
        return start
    common = done.stdout.strip()
    if done.returncode or not common or "\n" in common:
        return start
    common = os.path.normpath(os.path.join(start, common))
    root, config = os.path.dirname(common), os.path.join(".claude", "praxis.json")
    if os.path.basename(common) != ".git" or (not os.path.isfile(os.path.join(root, config))
                                              and os.path.isfile(os.path.join(start, config))):
        return start
    return root


def plugin_name():
    try:
        with open(os.path.join(ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            return json.load(f).get("name") or "praxis"
    except (OSError, ValueError):
        return "praxis"


def reads_description(tool, payload):
    """Whether this call may have returned a pull request's description. It errs toward yes: an extra
    note costs one sentence, a miss costs a review its isolation."""
    if MCP_PR_READ.match(tool or ""):
        method = str(payload.get("method") or "get").lower()
        return method in ("get", "")
    if tool != "Bash":
        return False
    command = str(payload.get("command") or "")
    for match in PR_VIEW.finditer(command):
        args = match.group(2)
        if "--web" in args or re.search(r"(^|\s)-w\b", args):
            continue
        fields = re.search(r"--json[ =](\S+)", args)
        # Without a field list the view prints the body; with one, only a named body or comments.
        if not fields or re.search(r"\b(body|comments)\b", fields.group(1)) or "--comments" in args:
            return True
    for match in PR_LIST.finditer(command):
        fields = re.search(r"--json[ =](\S+)", match.group(3))
        if fields and re.search(r"\bbody\b", fields.group(1)):
            return True
    for match in API_PR.finditer(command):
        args = match.group(2)
        if "graphql" in args:
            if re.search(r"\bbody(Text|HTML)?\b", args):
                return True
            continue
        if not re.search(r"(pulls|issues)/\d+/?(\s|$|['\"])", args) or re.search(r"vnd\.github(\.v3)?\.(diff|patch)", args):
            continue
        jq = re.search(r"(?:^|\s)(--jq|-q)[ =]('[^']*'|\"[^\"]*\"|\S+)", args)
        if not jq or "body" in jq.group(2):
            return True
    return False


def ran_work(transcript, name):
    """Whether this session's transcript shows the work skill invoked."""
    want = re.compile(r'"skill"\s*:\s*"' + re.escape(name) + r':work"')
    try:
        with open(transcript, encoding="utf-8", errors="ignore") as f:
            return any(want.search(line) for line in f if '"Skill"' in line)
    except (OSError, TypeError):
        return False


def main():
    event = json.load(sys.stdin)
    session = str(event.get("session_id") or "")
    if not SESSION.match(session):
        return
    if not reads_description(event.get("tool_name"), event.get("tool_input") or {}):
        return
    root = state_root(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd())
    if root is None:
        return
    project = os.path.realpath(root)
    if not os.path.isfile(os.path.join(project, ".claude", "praxis.json")):
        return
    try:
        with open(os.path.join(project, ".claude", "praxis", "acts", session + ".json"), encoding="utf-8") as f:
            marker = json.load(f)
    except (OSError, ValueError):
        marker = None
    if isinstance(marker, dict) and str(marker.get("act") or "").strip():
        return
    if not ran_work(event.get("transcript_path"), plugin_name()):
        return
    json.dump({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": NOTE}}, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
