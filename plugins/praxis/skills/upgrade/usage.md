# upgrade — usage

Move a dependency to a new version without losing anything that worked.

## When to use
- A dependency needs a newer version: a security fix, a feature, or keeping current.
- A major version is due and should follow its migration guide.

## Not for / use instead
- Replacing a dependency with a different one → work.
- Restructuring code without moving a dependency → work.
- Finding why something broke → debug.

## Examples
- `upgrade requests` — moves it, fixes what breaks, checks it and commits.
- `upgrade --dry-run` — what the upgrade would change and how risky it is.
- `upgrade --checkpoint-commit` — a commit at each step that leaves the checks green.
- `upgrade --changelog` — also adds an entry to the project's changelog.
- `upgrade --module=billing` — only within one subsystem, naming its owners.

## Gotchas
- It commits locally and never pushes.
- When the checks can't show it works, the change is left uncommitted.
