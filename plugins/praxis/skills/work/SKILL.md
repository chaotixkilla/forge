---
name: work
description: Take a piece of engineering work from a short request to a finished, committed, recorded and reported result. The entry point for engineering work in a praxis project.
metadata:
  flags:
    --task=<name>: continue the named task from its record instead of working out which task the request belongs to (a phase input, not a behavior module)
    --dry-run: state what was understood and the plan, then stop with nothing written (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

Every request takes the same four steps and ends the same way; what differs is how much each step needs. A question that produces nothing to review or keep is answered directly.

## 1. Understand

Read what the request touches and the decisions the project has written down.

Read the records of earlier tasks: they are under `tasks/` in the memory folder the host keeps for this project, outside the repository. When the request continues one, or `--task` names it, carry on from its record. When another task that isn't finished touches the same part of the project, take account of it and tell the user.

## 2. Plan

Decide what you will do and what done looks like. Carry on without stopping when the request and the project settle it, however large it is. What the user settled, now or in an earlier request, is done as they said: a risk you find in it goes in the closing report, beside what you decided, and is put to them first only when the harm couldn't be undone.

Put the plan to the user and wait for the answer, with the task's record opened (step 3) as *waiting for the user*, when a wrong guess would be expensive and the user hasn't settled it:

- a choice is open that would change what they get, how far to take the work included, and nothing in the request or the project settles it;
- the work is large and could reasonably be cut or ordered in another way;
- a step can't be undone, or reaches people or systems outside this checkout.

Ask everything at once, each question with the answer you recommend. When nobody can answer, take the recommended answer if it can be undone, and leave the rest undone. `--dry-run` ends here, with no record opened.

## 3. Do

When the work will change the project, open its record first, so that other sessions and the user can see it: one file for the request, at `tasks/<YYYY-MM-DD>-<short-name>.md` in that memory folder, a few lines saying what was asked, the branch it will be committed on, the worktree it is in, the parts it will change, and its state: *not started*, *under way*, *waiting for the user* and for what, or *finished*. Keep the state true whenever it changes. Work agreed but left for later, or for another session, gets a record too, as *not started*, with what that session needs to begin.

Where a skill owns a job the work needs, use it instead of improvising:

- judging a change: [review](../review/SKILL.md); judging how secure something is: [security-review](../security-review/SKILL.md)
- a failure whose cause isn't known: [debug](../debug/SKILL.md)
- a live service in trouble: [triage](../triage/SKILL.md), then [mitigate](../mitigate/SKILL.md)
- getting a change merged: [land](../land/SKILL.md), and [roll-out](../roll-out/SKILL.md) when it is also to be released; a review request goes through [vcs](../vcs/SKILL.md)
- a question the project can't answer: [deep-research](../deep-research/SKILL.md)
- a document people will come back to: [document](../document/SKILL.md). It is owed when the request asks for one, when the work makes an existing one wrong, or when somebody else has to run, undo or approve the result and the commits and existing documents don't tell them enough
- a message to other people: [communicate](../communicate/SKILL.md)
- a dependency moved to a new version: [upgrade](../upgrade/SKILL.md)
- independent pieces worth running at the same time: [coordination](../coordination/SKILL.md) for sessions of their own, [delegate](../delegate/SKILL.md) for a piece handed to another tool

Before you commit, read your own change once as somebody trying to break it, run whatever you doubt, and fix what turns out to be wrong. Get a second reading through [review](../review/SKILL.md) as well in two cases: a mistake would do harm that reverting the change doesn't undo, or the change is a new part of the system, not an edit to an existing one, and that part alters stored data, handles money or decides who gets access.

## 4. Finish

Whenever the work changed the project or settled something worth keeping:

- **Commit** it on a branch of its own, or on the current branch when that isn't the project's main one. One request is one branch unless the plan agreed otherwise. Each commit is one change a reviewer can follow on its own, so larger work takes several. Write messages the way the project does, or as Conventional Commits where it has no way of its own, and never add a line that credits Claude or another tool, even where the host asks for one. Push, merge or release only when asked for this work, now or earlier.
- **Record** it: complete the task's record, short enough to read in a minute, with its state, what was asked, what changed and why, what you decided, what was not done, how it was checked, how to undo it, and what to watch next time. Later work on the same task updates the same record.
- **Report** to the user: what they now have, what was not done and why, what you decided for them, and anything they need to do next. Lead with the outcome, and draw it when a picture explains it faster than words.
