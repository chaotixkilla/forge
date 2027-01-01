# spec — usage

Requirements that can be built and tested against, from a request that is still loose.

## When to use
- Somebody knows what bothers them, not yet what exactly should be true afterwards.
- An issue or a conversation has to become something people can build, test and approve against.

## Not for / use instead
- What is wanted is settled and the question is how → `plan`
- You first need to know how the system works → `understand`
- You want it built → `work`, which settles what it needs to along the way

## Examples
`spec exports are too slow` — find out what that means and write it down.
`--from-issue=<ref>` — start from an issue.
`--from-discussion=<ref>` — start from a conversation.
`--from-scope=<ref>` — stay within a plan somebody has approved.
`--first-pass` — see the outline first and steer.
`--strict` — nothing is left assumed or open at the end.

## Gotchas
- It may come back with questions; each has a recommended answer, so "yes to all" is enough.
- It doesn't say how to build it.
