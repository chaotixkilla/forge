# land — usage

Get a finished change into the shared line safely.

## When to use
- The work is done and should be merged.
- You want scattered local changes turned into clean commits (`--commit`).

## Not for / use instead
- Releasing a merged change to an environment → roll-out.
- Opening a review request for the change → vcs, or ask work to.

## Examples
- `land` — brings the current branch up to date, checks it and merges it the team's way.
- `land --into=develop` — lands into develop instead of the default branch.
- `land --commit` — shapes the working tree into commits and stops.
- `land --dry-run` — says what it would do.

## Gotchas
- It never merges past a failing check or a required approval; it stops and says what is missing.
