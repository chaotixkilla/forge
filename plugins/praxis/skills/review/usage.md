# review — usage

Judge a change someone is about to rely on, and return the findings that are real, in the order they matter.

## When to use
- A change is written and you want a second pair of eyes before it is committed, merged or applied.
- You want to decide whether to accept someone else's change.

## Not for / use instead
- A dedicated threat audit → security-review.
- Finding the cause of a failure that already happened → debug.
- Driving the running app to see it work → verify.

## Examples
- `review` — the working tree and this branch's commits.
- `review --change=142` — a hosted change.
- `review --rigor=high` — a harder look, always with a second reader who hasn't seen the first findings.
- `review --change=142 --prior=<that review>` — what changed since, and whether earlier findings are fixed.
- `review --gate` — ends with a pass or fail line for a pipeline.

## Gotchas
- Someone else's change, and any change where a mistake would be costly, gets that second reader without asking for it.
- A clean change gets a short answer; it doesn't look for something to say.
- It changes and posts nothing unless you ask.
