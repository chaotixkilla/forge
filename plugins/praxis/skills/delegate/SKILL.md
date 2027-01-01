---
name: delegate
description: Hand one bounded piece of work, or a second reading of a change, to another coding tool such as Codex, and check what comes back before it counts.
disable-model-invocation: true
metadata:
  flags:
    --dry-run: say what would be handed over, to which tool and with what brief, and run nothing (a phase input, not a behavior module)
  config_requires:
    - key: tools.delegate
      if_missing: degrade
---
Usage & examples — when to reach for this skill, and concrete invocations: see [usage.md](usage.md).

Another model sees different things and spends a different allowance. It knows nothing of this conversation, and its result is yours to answer for.

1. **Whether.** Hand work over when the user asks, or when `tools.delegate.roles` in the project's praxis settings names a tool for that kind of work; otherwise do it here. Work that needs the user's answers, publishes, pushes or merges stays here.
2. **Which tool.** The one the user or the setting names; with neither, the one with an adapter: [codex](adapters/codex.md). Read how much of its allowance is left first; when that can't be read, go on only if the user asked for that tool, and say so. When it can't run, or would go into paid extra usage, say so and do the work here, unless the user asked for that tool by name: then tell them when it is available again and let them choose.
3. **The brief** stands on its own: the goal and why, what done means and how it is checked, the files that matter, the decisions that bind it, what to leave alone, and the shape of the answer. It names by absolute path the praxis pages to follow, since the tool doesn't load them. For a second reading, give it the change and what it was meant to do, not your own opinion of it. A piece that changes files gets a worktree of its own through [workspace](../workspace/SKILL.md).
4. **Check what comes back** as you would a stranger's change: read it, run its checks yourself, and confirm each finding of a second reading against the code before passing it on. Send it back in the same thread with what failed, or finish it here.

`--dry-run` stops before anything runs.

The result is the work or the findings that survived the check, with which tool did them, what you corrected or discarded, and what it couldn't check.
