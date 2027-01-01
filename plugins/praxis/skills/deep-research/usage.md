# deep-research — usage

Answer a question the project can't answer itself, from outside sources that were read and checked.

## When to use
- A choice depends on facts outside the project: how something behaves, what it costs, whether it holds up.
- Sources disagree and somebody has to know who is right.

## Not for / use instead
- How this project's own code works → understand.
- Trying something out to see whether it works here → work, asking for an experiment.
- Writing the outcome up for other people → document or communicate.

## Examples
- `deep-research can we drop polling for webhooks with this provider` — the answer, checked, with its sources.
- `deep-research --deep …` — wider, more rounds; asks first.
- `deep-research --verify=strict …` — every claim checked and the answer argued against.
- `deep-research --verify=off …` — a quick scan, marked as unchecked.
- `deep-research --budget=40 …` or `--timebox=15m …` — the best answer within that limit.
- `deep-research --cited …` — a numbered reference for every claim.

## Gotchas
- "I found nothing" and "it isn't so" are different answers, and it says which one you have.
