# benchmark: usage

## When to use
- "Is this skill worth having?"
- "Did my change make it better or worse?"
- Before a release that changes how a skill behaves.

## Use instead
- Writing or fixing the skill: **build**, which calls this one.
- Checking files, links and names: **audit**.

## Examples
- `benchmark --plugin=<name> --skill=<skill>`
- `benchmark --plugin=<name> --skill=<skill> --against=bare --runs=2`
- `benchmark --plugin=<name> --dry-run`

## What may surprise you
- It starts real sessions and costs real money. It asks first, and starts no new session once the limit you agree is reached.
- "Remove it" is a normal answer.
- A few runs can't show small differences.
