#!/usr/bin/env python3
"""A benchmark session's PreToolUse hook: the file tools do not read under the folders it is given.

  python3 read_guard.py [--allow <dir>]... --deny <dir> [--deny <dir>]...

outcome_arms.py installs it with --deny-read, for a case whose finished work, or the sessions that
made it, are on this machine. An allowed folder inside a denied one stays readable. A search from a
folder that holds a denied one is refused too, since it would walk into it. A refusal exits 2 with
the reason on stderr, which the host shows the session. Shell reads are the sandbox's to stop.
"""
import argparse
import json
import os
import sys


def under(path, root):
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow", action="append", default=[])
    ap.add_argument("--deny", action="append", default=[])
    a = ap.parse_args()
    try:
        call = json.load(sys.stdin)
    except ValueError:
        return 0
    args = call.get("tool_input") or {}
    cwd = call.get("cwd") or os.getcwd()
    path = args.get("file_path") or args.get("notebook_path") or args.get("path") or cwd
    pattern = args.get("pattern") if call.get("tool_name") == "Glob" else ""
    if isinstance(pattern, str) and os.path.isabs(os.path.expanduser(pattern)):
        path = os.path.expanduser(pattern).split("*")[0]
    real = os.path.realpath(os.path.join(cwd, os.path.expanduser(path)))
    allow, deny = ([os.path.realpath(x) for x in xs] for xs in (a.allow, a.deny))
    if any(under(real, x) for x in allow):
        return 0
    search = call.get("tool_name") in ("Glob", "Grep")
    if any(under(real, d) or (search and under(d, real)) for d in deny):
        print(f"read refused: {path} is not part of this session's work", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
