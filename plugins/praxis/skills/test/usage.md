# test — usage

Write the tests that would catch a change being wrong, run them, and say what they show.

## When to use
- A change is written and has no tests, or tests that would pass even if it were wrong.
- A spec's requirements should each have a test.

## Not for / use instead
- Using the running app the way its users do → verify.
- Finding out why something fails → debug.
- Reading a change for problems → review.

## Examples
- `test` — what the request names, or else this branch's changes.
- `test --changed` — this branch's changes and what depends on them.
- `test --from-spec=docs/export.md` — also each requirement in that spec.
- `test --from-spec=docs/export.md --only=3,4` — only those two.
- `test --until=20` — run them twenty times, to find what fails only sometimes.
- `test --sandbox` — on throwaway data, with nothing sent outside.

## Gotchas
- It doesn't fix the code. A test that shows a real fault is left failing and reported.
