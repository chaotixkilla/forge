# roll-out — usage

Take a merged change out to an environment and find out whether it is healthy there.

## When to use
- A change is merged and should reach staging, production or another named environment.
- You want the health of a release judged, not only its status.

## Not for / use instead
- Merging the change → land.
- A live service in trouble → triage, then mitigate.

## Examples
- `roll-out --target=production` — releases what was merged, at a pace that fits its risk.
- `roll-out --target=staging --watch` — stays until the release and its signals settle.
- `roll-out --target=production --dry-run` — says how it would go out.

## Gotchas
- No environment named, no release: it asks.
- An accepted release is not a finished one; it reports what is running.
