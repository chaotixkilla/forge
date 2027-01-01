# understand — usage

Get a clear, checkable explanation of how something works and why, before anybody changes it.

## When to use
- The area is new to you, or what it does surprises you.
- Somebody is about to change something and needs to know what depends on it.

## Not for / use instead
- Something fails and you want the cause → debug.
- The answer is outside the project → deep-research.
- Deciding how to build something → plan.
- A document people will come back to → document.

## Examples
- `understand how the login handles an expired token` — the answer, with the places in the code.
- `understand --symbol=processPayment` — what it does and how it is used.
- `understand --from-code=src/billing/**` — what this code does and why it exists.
- `understand --read-only what does the migration runner touch` — runs nothing.
- `understand --deep --diagram the life of a request` — wider, with a picture; asks first.

## Gotchas
- It changes nothing. It may run something harmless to settle a doubt, unless `--read-only` is set.
- It answers the question and stops; it isn't a tour of the whole system.
