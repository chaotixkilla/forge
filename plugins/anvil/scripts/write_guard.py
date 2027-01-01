#!/usr/bin/env python3
"""A benchmark session's PreToolUse hook: the file tools write only under the roots it is given.

  python3 write_guard.py <root>...

outcome_arms.py installs it for every session, with the workspace, the session's own project folder
(where the host keeps its memory) and the temp directories as roots. Deny rules cannot say "the home
directory except this one folder", which a plugin's memory needs; this can. A write elsewhere is
refused with exit 2 and the reason on stderr, which the host shows the session. Bash writes are the
sandbox's to confine, not this hook's.
"""
import json
import os
import sys


def main():
    roots = [os.path.realpath(r) for r in sys.argv[1:]]
    try:
        call = json.load(sys.stdin)
    except ValueError:
        return 0
    args = call.get("tool_input") or {}
    path = args.get("file_path") or args.get("notebook_path")
    if not path:
        return 0
    real = os.path.realpath(os.path.join(call.get("cwd") or os.getcwd(), os.path.expanduser(path)))
    if any(real == r or real.startswith(r + os.sep) for r in roots):
        return 0
    print(f"write refused: {path} is outside this session's workspace and its own project folder", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
