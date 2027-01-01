# work — usage

Take a piece of engineering work from a short request to a finished result. Every request takes the same route and ends the same way: committed, recorded and reported.

## When to use
- You want something built, fixed, reviewed, shipped, investigated or explained, and want it finished rather than started.
- You're picking up a task from an earlier session, yours or another's.

## Not for / use instead
- One specific step on its own (review this diff, debug this failure) → that step's skill directly.
- A quick question that produces nothing to review or keep → just ask it.

## Examples
- `work add rate limiting to the export endpoint` — reads the project, builds and checks it, and leaves it on its own branch with a record.
- `work checkout is failing for EU users` — treats it as a live problem: how bad it is, how to restore service, then the cause.
- `work review change 230` — runs the review and reports what it found.
- `work --task=export-rate-limit now ship it` — picks the task up from its record and takes it through merge and release.
- `work --dry-run move the billing job to the new queue` — says what it understood and what it would do, and writes nothing.

## Gotchas
- It stops to ask only when a wrong guess would be expensive and you haven't settled it: an open choice that changes the result, large work that could be cut another way, or something that can't be undone or reaches beyond this checkout. What you have settled it does, and it tells you in the report about any risk it saw.
- Records live in the project's memory folder on this machine, outside the repository. Teammates see the commits and whatever you publish.
