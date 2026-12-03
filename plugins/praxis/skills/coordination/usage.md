# coordination — usage

A tool-layer interface skill: the single place a coordinating session runs one task's worker sessions. It fronts the `coordination` capability, so the coordinator names what it needs (start a worker, read its status, put a decision to the user) and this skill carries it out on the host the coordinator runs on: a project with threads, or a coordinator session with background workers.

## When to use
- A task's coordinator starts a worker for a unit with its brief, reads how each worker is doing, or collects a worker's result.
- A decision blocks a worker, and the coordinator puts it to the user as a decision card and records the answer.
- A worker sent back, stopped at a usage limit, or holding an answered card is resumed, or a finished worker is ended.
- The user asks where things stand: the overview of what needs them, who is working on what, and what is done.
- Approved sources, decisions or working-set links need to reach every worker.

## Not for / use instead
- Deciding how to split a task into units, or whether to coordinate at all → the caller: work, and its offer to coordinate.
- Handing a bounded piece of work to another model and taking back a structured result → the delegate capability, which a worker uses inside its own session.
- Making a worktree or setting up its environment → **workspace**.
- Messages to people or a team channel → **communication**.
- Publishing a page for readers → **artifacts**.

## Examples
- `start a worker` for unit U-3 with its brief — returns the worker's reference.
- `read a worker's status` — its state and open cards.
- `raise a decision` — records one card and adds it to the queue; `put the next decision` then shows it to the user.
- `render the overview` — Needs you, Workers, Now with the round page's link, Done, each row stamped with its age.
- `--dry-run start a worker …` — shows the host and the brief it would send, starting nothing.

## Gotchas
- **It does not judge the work.** What each brief says, and accepting a result, which means merging it and running the checks, are the caller's.
- **Workers need praxis where their worktrees start.** A worker in a fresh worktree has praxis only where praxis is enabled for every checkout of the repository, not for one path.
