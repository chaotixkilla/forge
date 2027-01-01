# plan — usage

A design somebody can build from, fitted to the system as it is.

## When to use
- What is wanted is settled, and how to build it isn't.
- There are several ways to do it, or it touches code, data or people that depend on what is there now.

## Not for / use instead
- What is wanted is still loose → `spec`
- You first need to know how the system works → `understand`
- You want it built, not only designed → `work`

## Examples
`plan specs/export.md` — design how to build what that file asks for.
`--from-spec=specs/export.md` — the same, answering to each requirement in turn.
`--prior-art=<path or link>` — start from something that already exists.
`--deep` — for a design that is costly to get wrong or hard to undo.
`--critics=3` — three independent readers challenge the design before you see it.

## Gotchas
- It designs and doesn't build.
- It doesn't change the requirements; what is wrong with them comes back to you.
