# Coordinated round

The pieces of one coordinated round, each with its units, the worker building it and whether the documentation has caught up with its merges, kept while the round runs.

**Reader and question.** Decider and reviewer: "who is building which piece of this round, where does each stand, and is the documentation behind what has been merged?"

**Page.** `own page`, under its round's title in the task's rounds and working records ([publish-and-link](../../phases/03-publish-and-link.md)), titled `Round <n> · Coordinated round`.

## Membership

One page per coordinated round ([coordinate](../../../work/modules/coordinate.md)), its subject the round. The coordinator files it with every filing it makes during the round, and its last filing, at close-out, leaves it as the round ended. Workers never file it: the coordinator is the round's only filer. (basis: maintainer, 2026-12-03 — one round page now, rather than a page per piece or waiting for cross-task coordination)

## Items

**Piece `PCE`.** One piece of the round, built by one worker.
- Fields: `round` text, the page's subject; `order` number, its n in `<key>-p<n>`; `worker` text, the worker's name; `units` list of the unit ids it builds; `state` enum `not started`, `accepted`, or the worker's state as coordination's latest status read of it returned (`ended`, `done`, `waiting on the user`, `answered`, `paused`, `failed`, `working`, `unconfirmed`): `not started` while it waits for capacity, with `worker` empty, and `accepted` once its later of acceptance and send-back is an acceptance, even after its worker ends; `merge` text, the commit of its latest accepted merge, empty before one; `merged_at` time, that merge's time; `filed_at` time, when the latest filing carrying the results of its latest accepted merge was made, the filing this page travels in counting, since the page is published only if it lands; empty before one.
- Body: none.
- Granularity: one piece.
- Change regime: `living`.
- Agreement: `none`.

A piece is **behind** when its `merged_at` is later than its `filed_at`, or it has a merge and no `filed_at`: the documentation doesn't yet show what was merged.

## Sections

1. **Where does the round stand?** Always. Prose: how many pieces are accepted of how many, which are behind, and the open cards the round waits on, by count.
2. **Who builds what?** Always. A table of every `PCE` in `order`: the piece, its worker, its units, its state, the age of its `filed_at` counted from the page's as-of, written as the coordination overview writes ages, and *behind* where it is.

## Checks

- *Computed:*
  - every `PCE` with `round` is page subject has `units` and `state`, and `worker` unless it is `not started`;
  - an `accepted` piece has `merge` and `merged_at`;
  - every unit of the round appears in exactly one piece's `units`;
  - the first section's counts equal the pieces by `state` and by behind.
- *Judgment:*
  - a piece shown as working whose worker the overview last read as ended or failed;
  - a behind piece the first section doesn't name.

## Minimum form

Before any worker starts: every piece `not started`, and the first section saying none has started.
