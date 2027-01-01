# debug — usage

Find out why something fails, prove it, and say what to change.

## When to use
- A crash, a wrong result, something that used to work, a test that fails now and then, an error in production.
- The cause isn't known, or somebody has a guess that nobody has tested.

## Not for / use instead
- A live service in trouble → triage and mitigate first; debug finds the cause once it is stable.
- Looking for faults nobody has met yet → review.
- Checking that something new works → verify.

## Examples
- `debug the export drops the last row` — the cause, shown, with the fix it recommends.
- `debug and fix the export dropping the last row` — also makes the fix, with its test.
- `debug --from-logs=./var/log/app.log` — starts from a log file.
- `debug --from-telemetry=<ref>` — starts from a monitoring signal.
- `debug --from-incident=<ref>` — starts from an incident's record.
- `debug --sandbox` — works only on throwaway copies.

## Gotchas
- It changes nothing in the code unless you ask for the fix.
- A failure it couldn't make happen again comes back with what was tried, never with a fix built on a guess.
