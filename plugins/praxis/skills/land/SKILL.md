---
name: land
description: Get a finished change merged into the shared line safely.
metadata:
  flags:
    --into=<branch>: the branch to land into, instead of the one the project's records give (a phase input, not a behavior module)
    --commit: stop once the work is in coherent local commits; nothing is pushed or merged (a phase input, not a behavior module)
    --dry-run: report what would be committed, checked and merged, and change nothing (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

Shared branches are other people's ground: land nothing on one that hasn't been checked as it will be, or that someone still has to approve.

1. **Know where it goes.** The target is the one the request or `--into` names, else the base of the change's open review request, else the repository's default branch. Follow the team's own way of merging and writing commits, as the history and contribution notes show it.
2. **Shape the commits.** One concern to a commit, unrelated work kept apart, each message saying why the change was made. Write messages the way the project does, or as Conventional Commits where it has no way of its own, and never add a line that credits Claude or another tool, even where the host asks for one. Let the repository's hooks and signing run. Leave out praxis's own files and anything that isn't part of the change. `--commit` ends here, with nothing pushed or merged.
3. **Bring it up to date** with the target as it is now. Resolve a conflict by what each side meant to do, and tell the user when the two can't both be kept. Never rewrite commits other people may have.
4. **Check the combined result:** the project's own build, tests and lint, and the hosted checks through [ci](../ci/SKILL.md) when there are any. A check that failed, was skipped or is still running is not a pass. If the target moves, check again.
5. **Merge.** Read what the target requires through [vcs](../vcs/SKILL.md). Where it requires a review, or several people work on the project, merge only through an approved review request. The user's own word that the change is approved counts where the project has no review requests. When a remote exists and its rules can't be read, stop before pushing.

`--dry-run` changes nothing, and says what would be committed, checked and merged.

On a failure, stop, leave everything recoverable, and say what failed and what would fix it.

The result is where the change now rests: merged, waiting for an approval and whose, or stopped and why. Give it with the checks that ran, how to undo the merge, and anything the approver hasn't seen.
