# verify — usage

Whether a change really works, found out by using it.

## When to use
- The tests pass and you want to know that somebody can actually use it.
- You are about to merge or ship something whose failure the tests wouldn't show.
- You want each requirement of a spec checked against the running thing.

## Not for / use instead
- Judging the code itself → `review`
- Writing or running tests → `test`
- Something is known to be broken and you want the cause → `debug`

## Examples
`verify` — check what the current change says it does.
`--flows=checkout,password-reset` — check exactly these.
`--from-spec=specs/checkout.md --only=R2,R5` — answer for these two requirements.
`--sandbox` — for anything that sends, charges or deletes.
`--ux` — also report what is confusing.
`--as-user="somebody using a screen reader"` — also go through it as that person.

## Gotchas
- "Holds" means the things that were checked, where they were checked, and no more.
- It reports what is broken and doesn't repair it.
