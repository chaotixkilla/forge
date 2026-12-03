# delegate — usage

A tool-layer interface skill: the single place a session hands a bounded piece of work to an executor and takes back a structured result. It fronts the `delegate` capability, so a worker names the role and the brief, and this skill picks the executor by the router and runs it.

## When to use
- A worker hands a unit's implementation to another executor with a brief, a worktree and a result schema.
- A review step wants a blind review, or a counter-review by the model that did not do the work.
- A delegation needs a follow-up in the same thread, such as an answer or a fix.
- A coordinator checks which executors have usage left before planning.

## Not for / use instead
- Running a worker session for a unit beside a coordinator → **coordination**.
- Deciding whether a result is good enough → the caller, which checks it at the boundary.
- Making or tearing down a worktree → **workspace**.

## Examples
- `run a delegation` for role `develop.implement` with a brief and a worktree — returns the result and its thread reference.
- `resume a delegation` with the thread reference and "the tests fail on line 40; fix it".
- `read availability` — usage, window and reset per executor.
- `--dry-run run a delegation …` — shows the executor the router would choose and why.

## Gotchas
- **It never accepts the work.** The caller runs the tests and reads the diff before anything counts as done.
- **A small job may not be worth delegating.** Each run to another executor carries a fixed start-up cost.
- **A pinned role waits.** When its executor is out of usage, the work waits for the reset rather than moving.
