# session — coordination adapter

Implements the **coordination** capability with Claude Code background sessions: the coordinating session is the user's own praxis session, and each worker is a background session started from the CLI in its own worktree of the repository. The [coordination](../SKILL.md) skill names the operation and dispatches here. The records live under `.claude/praxis/coordination/<task>/` in the main checkout: `workers/<name>.json` (status), `results/<name>.json`, `coordinator.json` and `shared/`. Resolve every command's current flags with `claude --help` and the subcommand's `--help` before first use rather than from here. This host reports no capacity and marks no worker ended, so no capacity cap applies.

**This host's coordinator:** any Claude Code session no other host's test claims; it needs no test of its own.

## Operations

1. **Start a worker** — in the worktree the caller gave (none given returns permanent), run `claude --bg -n "<task> · <unit>"` with the prompt: the brief, then this host's record paths for the worker, `workers/<name>.json`, `results/<name>.json` and `shared/` under the coordination folder's absolute path, with every field of the port's worker status and result records and the decision card's eight fields. Return the port's worker name, the session name and its id. Find the new session's id in `claude agents --json` by its name.
2. **Read a worker's status** — read its row in `claude agents --json`, its status record and its result record, copy its cards and answers as the port says, then map to the port's states (basis: derived from the port's states):
   - listed as ended in the coordinator record → ended, before any row is looked up, since end removes the row;
   - no row for a worker not ended → the port's states with its session gone, so it is never waiting or working: done, answered, paused or failed as its records say; its open cards are reported with the session gone, for the caller to end the worker and restart the unit;
   - result says done and no send-back stands → done;
   - one of its cards open, or a row whose state is blocked → waiting on the user (a blocked row with no card is a prompt in that session, for the user to answer with `claude attach <id>`);
   - its result is blocked and its card no longer open → answered;
   - row idle, and its status `phase` is `paused` → paused;
   - row idle or done otherwise, or a send-back that stands → failed;
   - row busy → the progress check: take a reading, the byte length of `claude logs <id>` and its time, and compare it with the coordinator record's previous reading for that worker. If the previous one is missing, older than the port's reading window, or younger than one minute, take a second reading one minute later and compare those. Growth → working; none → unconfirmed, its age measured from the last reading that showed growth, or from its start when none has. Write the readings to the coordinator record. (routed to maintainer: a one-minute second reading; long enough for a working session to write)
   - any other row state → unconfirmed, with the raw state.
3. **Collect a worker's result** — read `results/<name>.json` as written. With none, return not-found and the end of `claude logs <id>` as evidence.
4. **Raise a decision** — write the coordinator card to `coordinator.json` asks with its id and `raised_by` null.
5. **Put the next decision** — at the end of the coordinator's message, the card's fields as labelled lines with its options lettered and the recommended one marked, so the user answers by id and letter; a worker's card names `claude attach <id>` as where the user answers it.
6. **Record an answer** — write a coordinator card's answer against its id in `coordinator.json`.
7. **Record an acceptance or send-back** — write it to `coordinator.json`.
8. **Resume a worker** — `claude --resume <id> --bg` with the prompt: for `sent_back`, the failure to fix; for `answered` or `limit`, "continue".
9. **End a worker** — `claude stop <id>`, then `claude rm <id>`, both skipped when its row is gone, and list it as ended in the coordinator record.
10. **Render the overview** — the port's four sections from the coordination folder, written in the coordinator's message.
11. **Update the coordinator's state** — write the keys to `coordinator.json`.
12. **File shared context** — write the item as `shared/<slug>.md`, the slug made from its title as the port makes worker names, a re-filed title replacing its file and an item with no title returning permanent; every brief points there.

## Failure surface

- **The CLI has no background sessions, or `claude agents` is missing** → unavailable.
- **No row answers to the name or id, and no record names that worker** → not-found. Never guess a near name.
- **A message to a running worker** → unsupported: workers are reached by resuming them.
- **The machine slept or restarted** → each worker's state is re-read before anything is reported; whether background sessions survive is unknown until a trial shows it.
