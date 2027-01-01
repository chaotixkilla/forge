---
name: status
description: Say where work stands, for one task or all of them, checked against the repository, and clear away what finished work left behind.
metadata:
  flags:
    --task=<name>: only the named task, in more depth (a phase input, not a behavior module)
    --tidy: after the same checks, clear what finished tasks left behind without asking (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

1. **Gather.** Read the task records, under `tasks/` in the memory folder the host keeps for this project, outside the repository. Then look for work no record mentions: branches, worktrees and open review requests of the user's that have changes the main line doesn't. When the question is about one thing, or `--task` names it, stay with that.
2. **Check each against what is really there,** since a record is only as true as its last update. Does its branch have the commits it claims? Is there uncommitted work? Has it been merged, or is it waiting for review or failing its checks, read through [vcs](../vcs/SKILL.md) and [ci](../ci/SKILL.md)? Where the record and the repository disagree, go by the repository and say so; where a record gives no state, take it from the repository and what the record says was done. What isn't set up or couldn't be reached is reported as not checked, never as fine, and doesn't hold up the rest.
3. **Tell them,** in this order, leaving out a part that is empty:
   - **Needs you:** a question, an approval or a decision, with what it holds up. Put the question so that it can be answered from here, with the answer you recommend.
   - **Under way:** what is done, what is left, and when it last moved.
   - **Finished:** what the user now has, and whether it is merged or released. Only what is recent or still needs something.
   - **Not started.**

   One line for each task, by what it is for, not by its branch name, the most pressing first. Two tasks that change the same part, or one that waits for another, are said, and drawn when there are more than a few. Close with what you would do next. For one task, give the same in more depth: what was decided, what was checked, and what remains.
4. **Correct the records** that were out of date, without asking. **Offer to clear up** the worktrees and environments of finished tasks, when nothing in them would be lost, naming each. On a yes, or with `--tidy`, remove them through [workspace](../workspace/SKILL.md); an environment's data goes with it.
