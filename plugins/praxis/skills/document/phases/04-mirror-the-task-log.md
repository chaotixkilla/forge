A stale line in the task log tells a colleague a task is still open when it isn't.

## When the log is on

Read `tools.artifacts.task_log` from the project's praxis settings: `true` keeps the log, and `false` skips this phase; absent or unreadable, keep it. (basis: maintainer, 2026-09-30)

Mirror only a filing whose task record's publish landed, a `partial` one that updated the task record's page included, but not one whose held page is the task record. A failed filing leaves the log as it stood, and the next filing that lands brings the task's row up to date. (basis: derived — the entry a filing is handed reaches the memory only once it lands, so a log mirrored from a failed one would show a status the memory never held)

## Update the task's row

Every filing that lands is mirrored, a round reopened and closed in one session included, since each one may move the task's row. Fetch the log through [artifacts](../../artifacts/SKILL.md) at its location and change only the rows this filing moves, from the entry this filing was handed, never from the other entries:
- **the task's own row**, found by its task key, never by its position (basis: field findings, 2026-11-19 — a row found by position overwrote another task's): rewritten in place when its section stays the same, moved to the section, and for a closed task the month heading, its entry now places it in when that changed, and added there when the log has no row for it;
- **each Open row** with no update for the idle period or longer, moved to Idle unchanged.

A moved or added row takes its place by date, newest first, under the order [task-log](../rules/types/task-log.md) pins, a month heading added or removed as its first row arrives or its last leaves, and a section's empty line likewise. Then publish the page, its other rows as fetched, as Publish it says. (basis: field findings, 2026-12-01 — a rebuild from over a hundred entries was the costliest part of a filing)

## Rebuild it as a repair

Rebuild the whole page when the log has never been published, when its fetch answers not-found or `unauthorized` (then publishing it new, not in place, and replacing the location kept for it), when it comes back without the sections [task-log](../rules/types/task-log.md) pins, when a task key has two rows, or when the user asks; a fetch that answers `unavailable` stops as below: from the task memory entries — every `task-<key>` entry, closed tasks included, with the entry this filing was handed in place of its task's own — one row each, in the sections that type pins, each section with its own columns.

## Publish it

Publish it through [artifacts](../../artifacts/SKILL.md) as type `task-log`, at the directory `task-log/` under the home's destination ([find-the-task-documentation](01-find-the-task-documentation.md)) on a file backend, or as a page titled `Task log` on any other: new the first time, in place (`--idempotent`) after. Off a file backend, keep the location the first publish returns in a memory file named `praxis-task-log` (not `task-…`, which would read as a task's entry), and pass it as `--to` on every later publish. (routed to maintainer: the log's location kept in memory beside the task entries it mirrors, since a second store for it would drift from them.) The page holds this user's tasks alone. (routed to maintainer: kept from one user's entries, since other developers don't run praxis.)

When the artifacts port reports the backend unavailable, say the log wasn't updated; the task's documentation is unaffected. Under `--dry-run`, show the page and write nothing.
