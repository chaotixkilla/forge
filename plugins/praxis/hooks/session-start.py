#!/usr/bin/env python3
"""praxis SessionStart hook.

In a project with praxis settings (.claude/praxis.json in the repository's main checkout), gives
the session praxis's guidance: when to use the work skill, where tasks are recorded, and the
standing posture for code comments, with a notice when output.comments holds a value the
report-style-settings rule doesn't define. When the installed praxis's version differs from the one
init last ran under, it says so once per version. It never blocks: on any error it exits 0, and the
session starts as it would without praxis.
"""
import json
import os
import subprocess
import sys

GUIDANCE = (
    "praxis is set up in this project. Do engineering work through the praxis work skill, whether or "
    "not the user names it; when they ask for one specific step, such as reviewing a diff or debugging "
    "a failure, use that praxis skill directly, and the status skill when they ask where things stand. A quick question that produces nothing to review or "
    "keep is answered directly. Earlier and current tasks are recorded in this project's memory "
    "folder, under tasks/."
)

# The standing posture for code comments, from output.comments (craft's report-style-settings rule),
# stated here because most comments are written outside a praxis run.
COMMENTS = {
    "why-only": "Code comments in this project: write one only where the code cannot carry the meaning itself.",
    "match-codebase": "Code comments in this project: follow the comment density of the surrounding file.",
}


def state_root(start):
    """Where praxis keeps this project's config and state (init's write-and-validate): the parent
    of the repository's git folder when that is named .git, so every worktree shares them. start itself
    outside a repository, when git's folder has another name (as a bare repository's, a submodule's or a
    separate git dir's usually does), or when only start holds a config, as an older praxis set up in a
    subfolder. None when git doesn't answer within five seconds (a healthy one answers in milliseconds),
    so the caller stays silent rather than read the wrong place."""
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


def postures(cwd):
    """The standing postures the config sets for work outside a praxis run. An absent or unreadable
    setting takes the default silently; a value the rule doesn't define takes it and says so."""
    value = None
    try:
        with open(os.path.join(cwd, ".claude", "praxis.json"), encoding="utf-8") as f:
            value = (json.load(f).get("output") or {}).get("comments")
    except (OSError, ValueError, AttributeError):
        pass
    if value is None or value == "":
        return COMMENTS["why-only"]
    if isinstance(value, str) and value in COMMENTS:
        return COMMENTS[value]
    return (COMMENTS["why-only"] + f" output.comments in {os.path.join(cwd, '.claude', 'praxis.json')} is {json.dumps(value)}, which "
            "isn't one of why-only or match-codebase, so the default, why-only, applies. Tell the user, so "
            "they can correct it.")


def older_records(project):
    """A line saying where an older praxis kept its task records, while they are still there. They are
    left as they are: a session reads the one it needs, and an older praxis could still be put back."""
    docs = os.path.join(project, ".claude", "praxis", "docs")
    if not os.path.isdir(docs):
        return ""
    return (f" Tasks worked on with an older praxis are documented under {docs}, with a task-<name>.md file in the "
            "memory folder for each one still open. Look there when a request continues one, or when the user asks "
            "where things stand, and give it a record under tasks/ when you take it up; leave the old files as they are.")


def version_notice(project):
    """A line saying the installed praxis differs from the version init last ran under, given once per
    installed version: the version shown is recorded in .claude/praxis/seen-version, and an equal one there
    keeps it quiet. Empty when the versions match or either can't be read."""
    try:
        with open(os.path.join(os.environ.get("CLAUDE_PLUGIN_ROOT", ""), ".claude-plugin", "plugin.json"),
                  encoding="utf-8") as f:
            installed = str(json.load(f).get("version") or "")
        with open(os.path.join(project, ".claude", "praxis.json"), encoding="utf-8") as f:
            recorded = str(json.load(f).get("praxis_version") or "")
    except (OSError, ValueError, AttributeError):
        return ""
    if not installed or installed == recorded:
        return ""
    seen = os.path.join(project, ".claude", "praxis", "seen-version")
    try:
        with open(seen, encoding="utf-8") as f:
            if f.read().strip() == installed:
                return ""
    except OSError:
        pass
    os.makedirs(os.path.dirname(seen), exist_ok=True)
    with open(seen, "w", encoding="utf-8") as f:
        f.write(installed + "\n")
    was = recorded or "an earlier version that didn't record one"
    return (f" praxis is now {installed}, and this project's setup was last reviewed under {was}: tell the user "
            "once, and suggest running /praxis:init, which reviews the setup slot by slot and offers what changed.")


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    root = state_root(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd())
    if root is None:
        return
    project = os.path.realpath(root)
    if not os.path.isfile(os.path.join(project, ".claude", "praxis.json")):
        return
    context = GUIDANCE + " " + postures(project)
    try:
        context += older_records(project) + version_notice(project)
    except Exception:
        pass
    json.dump({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
