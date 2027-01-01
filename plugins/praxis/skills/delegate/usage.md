# delegate — usage

Hand one piece of work, or a second reading, to another coding tool and get back something checked.

## When to use
- You want Codex to do the heavy part while this session steers, for example when your Claude usage is nearly spent.
- You want a change read by a different model from the one that wrote it.

## Not for / use instead
- Splitting a large job between several workers → **coordination**, which can give a piece to another tool through this skill.
- An ordinary review → **review**.

## Examples
- `delegate have Codex implement the export endpoint` — writes the brief, runs it in its own worktree, checks the result and tells you what it corrected.
- `delegate ask Codex to review this branch` — a second reading, each finding confirmed before you see it.
- `delegate --dry-run …` — shows the brief and the tool, and runs nothing.

## Gotchas
- It is only used when you ask or your project's settings give it a kind of work: `"roles": {"review": "codex"}` under `tools.delegate`.
- Each hand-over has a start-up cost, so a small job is quicker done here.
