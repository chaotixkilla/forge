---
name: coordination
description: Split one large job between several workers — background agents, sessions the user opens, or threads of a Claude Project — keep the plan and the decisions in one place, and join what comes back into one reviewed result.
disable-model-invocation: true
metadata:
  flags:
    --dry-run: say how the job would be split and who would do each piece, and start nothing (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete invocations: see [usage.md](usage.md).

The user gets one job done, not several to look after. Whoever splits it keeps the plan, the user's questions and the result.

1. **Decide whether to split.** Split when the pieces can be built and checked without waiting for each other and doing them together saves real time. Pieces that change the same code, or that keep needing each other's answers, are one worker's, in order. Settle first what the pieces share, such as a format or an interface, and build it before anything that relies on it.
2. **Write it down.** The job has a task record, with the plan and the branch it all ends on, and each piece has one of its own beside it, in `tasks/` in the memory folder the host keeps for this project: its state, which you keep true from what the workers report, what it must deliver and how that is checked, its branch, what it takes from other pieces and gives them, and every decision that binds it. A decision that binds several pieces goes into each of their records.
3. **Hand out the pieces,** each with the path of its record, what done means, what it must leave alone, and to stop and return the question when a choice is open that would change what the user gets. Each works in its own worktree, on its own branch, cut from the job's branch once what the pieces share is committed there. Who takes them:
   - agents of this session, in the background, unless the user wants otherwise;
   - sessions the user opens: give them the opening message for each, ready to paste;
   - threads of a Claude Project, when the user is steering from one: [projects](adapters/projects.md);
   - another tool: [delegate](../delegate/SKILL.md).
4. **Keep the thread.** Questions come to you. Answer from what the user has settled, and put the rest to them together, with what each one holds up. When a decision changes, correct every record it binds and tell the workers it reaches. Say where a piece stands only from what you have just read.
5. **Join them.** A worker's word that it is done is a claim: read its change and run its checks. Bring the pieces together one at a time on the job's own branch, with the tests run after each, and send back what fails to whoever built it. When all are in, have the whole read as one change by [review](../review/SKILL.md), since faults between pieces are nobody's piece.

`--dry-run` ends after step 1, with no record written.

The result is one branch with everything on it, checked and reviewed together; what each piece delivered; which were sent back and why; and what is left. Worktrees that are no longer needed go through [workspace](../workspace/SKILL.md).
