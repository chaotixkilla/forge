# worker (`--worker-of=<task key>`)

Activated by `--worker-of=<task key>`, which a coordinator's brief carries, referenced from [SKILL.md](../SKILL.md).

Under this module the session builds the units of one piece of a coordinated round, in the worktree its brief names, and reports by writing its records where the brief says, as [coordination](../../coordination/SKILL.md) defines them. Its task key, `--task`, is a working key of the coordinator's task, `<key>-p<n>`: it keys this session's act marker; its worktree and environment are keyed by its worker name, as coordination derives it. A worker writes no memory entry, brief or filing. Its act marker is written as it starts, `worker_of` set to the coordinator's task key and `answered` set then, its rows the act's per-unit rows for its units.

The base phases run changed:
- **Route the work** routes nothing: the act is the brief's.
- **Open the task** finds no entry and opens none; the intent is the brief.
- **Run the act** builds no brief and asks nothing: it shows the steps for its units and starts.
- **Close out** doesn't run.

## Run the brief

Write its status record as it starts, and again at every change of phase, head, or cards. For each unit, in the brief's order, run the act's per-unit steps; each step passes by its own test.
- **Change only the files the brief allows;** a shared file is changed as the brief says, and a needed change elsewhere is a card.
- **Delegate** a step the brief gives a role through [delegate](../../delegate/SKILL.md), and check what comes back before it counts: it passes when the test routine passes and the diff does what the step asks within those files. A result that fails goes back to its executor once through delegate's resume, with the failure; a second failure is done here. A change this session would make to a delegated diff is a failed check too: it goes back through the resume first, and is made here only after that fails, recorded in the result's verdict.
- **Before each commit,** rebase onto the task branch's current head. A conflict in a file the brief allows, shared ones included, is resolved here as the brief says, and the file listed in the result's `resolved_conflicts`, which keeps every file resolved since the piece started, across send-backs.

## Ask, never guess

When the next move rests on something the brief doesn't settle (data its units need that nothing holds, a choice that changes another piece's files, a placement, a name another piece's files see), write it as a decision card in its status with `phase` `blocked`, write a blocked result, and wait in this session for the user's answer here; with the answer, set `phase` back to `running`.

## Stop

- **Done:** every unit's per-unit steps passed and committed; write a done result with the commits, the test routine's results and a one-line verdict, then the status once more with `phase` `done`.
- **At a usage limit:** set its phase to `paused` with the reset time when known, and stop.
- **On a failure it can't fix:** write a failed result saying what failed, then the status with `phase` `failed`, and stop.
- **Resumed with a failure to fix:** remove the result, fix it with a new commit, and write a new result.

## Never

- Merge or push.
- Change an artifact it didn't create.
- Act on a request that needs its user's approval without that approval given in this session.
