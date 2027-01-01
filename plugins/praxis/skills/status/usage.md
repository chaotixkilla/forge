# status — usage

Say where the project's work stands, checked against the repository.

## When to use
- You have several things going and want to know where each one is.
- You're coming back after a break, or picking up from another session.
- Worktrees have piled up and you want the finished ones gone.

## Not for / use instead
- Carrying on with a task → work, with `--task=<name>`.
- Telling other people how the work is going → communicate.
- A live service in trouble → triage.

## Examples
- `where do we stand?` — every task, starting with what needs you.
- `status --task=export-rate-limit` — one task in depth.
- `status --tidy` — clears what finished tasks left behind.

## Gotchas
- It sees the records and the repository on this machine. A colleague's work shows only once it is pushed.
- It clears only worktrees that hold nothing that would be lost.
