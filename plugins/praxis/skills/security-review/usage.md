# security-review — usage

Find what an attacker could really do to a system or a change, worst first, with the path shown.

## When to use
- A system or component needs a dedicated look at its security before it ships.
- A change touches access, secrets, untrusted input or data that belongs to different parties.

## Not for / use instead
- Judging a change as a whole → review.
- Proving an exploit works against the running app → verify.
- Finding the cause of something that already happened → debug.
- Researching a class of vulnerability in general → deep-research.

## Examples
- `security-review` — the whole subject.
- `security-review --changed` — this branch's changes and what they newly reach.
- `security-review --threat-model=LINDDUN` — by a named framework, here a privacy one.
- `security-review --standard=asvs` — which of a standard's controls hold.
- `security-review --exhaustive` — every entry point and threat; asks first.
- `security-review --sarif=findings.sarif` — also writes a document other tools can read.
- `security-review --gate --severity-min=critical` — for a pipeline; fails only on critical findings.

## Gotchas
- It reads the code and never attacks anything running, so "traced" is as sure as it gets.
- Finding nothing is a valid result, and it says which attackers it considered.
