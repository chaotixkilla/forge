---
name: delegate
description: Hand one bounded piece of work (implement a unit to a brief, review a diff blind, counter-review) to an executor chosen per call, and return its structured result; also resume a delegation or read each executor's availability. A tool-layer port, called by other skills.
metadata:
  flags:
    --dry-run: show the executor the router would choose and why, without running anything
  config_requires:
    - key: tools.delegate
      if_missing: degrade
---
Usage & examples — when to reach for this skill, and concrete invocations: see [usage.md](usage.md).

A thin port over the executors that can take a bounded piece of work, one adapter each, named by their provider keys in `tools.delegate.roles`. It names the capability; each executor's adapter holds the concrete calls.

1. Route a run (a resume keeps the executor its thread reference names; reading availability routes nothing). Availability is read fresh before every run and resume, and a reading whose reset time has passed counts as nothing used. Take the first of these that decides, then confirm availability:
   1. **What the work needs.** Work that talks to the user or must choose between options its brief leaves open, writes praxis's records, act markers, filings or documents, publishes anywhere, merges or pushes, or needs praxis's hooks to hold, is not delegable: return permanent, since the caller does it itself. (basis: maintainer, 2026-12-02, ratified routing)
   2. **Diversity.** A role ending `.counter` and not pinned runs on the executor that did not do the work under review, which the caller names; when that executor is unavailable, it runs on the same one as a blind review and the result is marked not cross-model. (basis: maintainer, 2026-12-03)
   3. **The role map.** The role's executor in `tools.delegate.roles`, which maps a role to `codex`, `claude-code`, or `{executor, model, effort}`; with none set, `develop.implement` and every `.counter` role go to `codex` and every other role to `claude-code`. (basis: maintainer, 2026-12-03)
   4. **Availability.** An executor is unavailable when its latest reading shows 95% or more used in any window whose reset hasn't passed, when it is not installed or signed in, or when a run stopped on its limit and the reset has not passed; an executor with no readable usage counts as available. The port keeps no memory between calls: a run that stops on a limit returns unavailable (refused for a pinned role), and is never rerun on the other executor by the port, since its worktree may be partly changed. A role listed in `tools.delegate.pins` keeps its mapped executor, diversity included, and when that executor is unavailable waits: return refused with the reset time. An unpinned role moves to the other executor; with both unavailable, return unavailable with the earlier reset time. A resume whose executor is unavailable returns the same way. (basis: maintainer, 2026-12-03)

   Whenever the chosen executor differs from the role map's, the result carries one routing line naming the role, the mapped executor, why, and who takes it, for example "review.counter was mapped to codex; codex is at 96%; claude-code takes it, blind, not cross-model".
2. Take the requested operation and its inputs from the caller, one of:
   - **run a delegation** (role, brief, worktree, result schema, and for a `.counter` role the executor that did the work): the executor works in that worktree to the brief and returns a result matching the schema, with a thread reference: `{executor, id, worktree, schema}`;
   - **resume a delegation** (thread reference, follow-up): the executor the reference names continues that thread, in its worktree and to its schema;
   - **read availability**: for each executor, each window's percent used, length and reset time, or unknown, each with when it was read.

   A run or resume still going after 45 minutes is stopped and returns retryable, with its output so far as evidence. (basis: maintainer, 2026-12-03)
3. Dispatch to the matching adapter: the concrete calls live in adapters/&lt;executor&gt;.
4. Return the result: the executor's result with its thread reference, and the routing line when there is one; the availability readings. A result counts as returned only when it parses as one JSON object with every key the schema requires, and a thread reference exists; otherwise permanent for that run, with the evidence. A failure is classed by the first "no" in this cascade: can this executor do the operation? (no → **unsupported**) is it installed and signed in, and, for a role not pinned, within usage? (no → **unavailable**) does the thread exist? (no → **not-found**) did a transient fault or the time bound stop it? (yes → **retryable**) is the request invalid as asked, such as work that isn't delegable or a malformed result? (yes → **permanent**) does it wait on something only the user can do, or on a pinned role's reset? (yes → **refused**, with the reason). Never a raw executor error. (basis: derived from the sibling ports' failure cascade)

## Guarantees

What every adapter keeps; an operation that can't keep one is `unsupported`:

- **The port never accepts a result.** It returns what the executor produced; the caller verifies it at the boundary.
- **No delegation runs into extra usage.**
- **Every departure from the role map is said**, in the result's routing line.
- **A delegation changes files only in the worktree it was given.**

(basis: maintainer, 2026-12-02, ratified principles)

**`--dry-run`** runs step 1 and stops: it returns the executor that would be chosen and the routing line, and runs nothing.
