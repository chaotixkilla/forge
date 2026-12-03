# projects — coordination adapter

Implements the **coordination** capability on a Claude Projects project: the project's coordinator conversation on claude.ai is the coordinating session, and each worker is a project thread that runs on the user's machine through Remote Control, in its own worktree of the repository. The [coordination](../SKILL.md) skill names the operation and dispatches here. The project's thread, memory and choice-card tools may be deferred and are named by the host, not here: find each among the coordinator's own tools before its first call, and read its parameters from its live schema.

**This host's coordinator:** a session whose own tools from the project host, deferred ones included and a connector's tools excluded, offer starting a project thread.

## Before the first worker

- **A local environment for the repository.** Threads run locally only while the user runs `claude remote-control` in the repository with worktree spawning (`--spawn worktree`, and no session created in the main checkout; flags per its `--help`). Its status line shows its capacity (`Capacity: n/N`), which the coordinator can't read. Before the first start, this adapter asks the user, as a plain question since it asks for facts and decides nothing, whether it is running there and with what N, and the next start after the user's reply writes N to the coordinator record's `capacity` before checking it; until then, start returns refused (basis: derived from the 2026-12-03 trial); that is the capacity this adapter reports, and every thread on that local environment, from any task, that is neither Idle nor Resolved holds it.
- **The folder grant.** The first local thread after Remote Control starts, or restarts, waits on a card in the project conversation asking the user to allow work in the folder.

## Records on this host

The worker's status and result records stay on the user's machine, where the coordinator can't read them. The coordinator reads each thread's state from the project's Threads pane and its records from what the thread posts back to the project conversation, quoted with their time. A thread's current result is its latest result post, unless it posted a status after it, which means it went on. The coordinator record lives in project memory as one entry named `praxis coordination · <task key>`.

## Operations

1. **Start a worker** — start a project thread on the local environment with the brief as its first message, named `<task> · <unit>`; to the brief add that the thread posts its status and, when it stops, its result to the project conversation, each with every field of the port's worker status or result record and each card's eight fields, answer and its time, the status at least once per the port's report window. Remote Control gives it a new worktree under the repository. Return the port's worker name, the thread's name and its reference.
2. **Read a worker's status** — unless Resolved, copy its cards and answers from its latest status and result posts as the port says, then map the Threads pane to the port's states (basis: derived from the port's states); this host has no progress check, so the report-age test applies:
   - Resolved → ended, with nothing copied, as when the user resolved it in the pane; this is the host marking it ended.
   - A posted result whose status is done, with no send-back standing, in any pane state → done.
   - Waiting on you, Ready for review with no done result, or one of its cards open → waiting on the user.
   - Idle, with a blocked result whose card is no longer open → answered.
   - Idle, its latest report or the project's notice saying it stopped at a usage limit → paused.
   - Idle otherwise, or a send-back that stands → failed.
   - Working or Landing → working or unconfirmed by the port's report-age test.
   - Any other pane state → unconfirmed, with the raw state.
3. **Collect a worker's result** — its current result post; a thread that went on, or never posted one, returns not-found.
4. **Raise a decision** — record the coordinator card in the coordinator record. A thread's own card stays in the thread, because the thread's safety check refuses a relayed answer.
5. **Put the next decision** — a coordinator card as the coordinator's choice card, its options as the choices with the recommended one marked, and its other fields as labelled lines in the message directly above it; a thread's card in full, naming the thread the user answers it in; batched, each coordinator card as its own choice card and each thread card in full, in one message.
6. **Record an answer** — a choice card's answer is written to the coordinator record against its id.
7. **Record an acceptance or send-back** — write it to the coordinator record.
8. **Resume a worker** — an answered thread goes on in the thread: return unsupported, naming it. After a usage limit, return unsupported, since the coordinator can't resume a thread: it continues on its own when the project's setting to continue threads after limits reset is on, else the user reopens it, which the return names. With a sent-back failure, return unsupported, since the coordinator can't message a thread until a trial shows it can, naming the thread the user replies in and the message to send it: the failure to fix.
9. **End a worker** — mark the thread resolved and add it to the coordinator record's `ended`. Remote Control keeps the thread's worktree when the session goes idle; removing it is workspace's.
10. **Render the overview** — the port's four sections, written in the coordinator's message, with a pointer to the project's Threads pane.
11. **Update the coordinator's state** — write the keys to the coordinator record.
12. **File shared context** — put the item in the project's Context through the coordinator's tools, so every thread reads it; a re-filed title replaces its entry.

## Failure surface

- **The user says Remote Control isn't running in the repository, or a thread start can't reach it** → unavailable, starting nothing: never a cloud thread instead, since praxis's state does not survive a throwaway copy.
- **Capacity is full** → permanent, naming the threads holding it (basis: derived from the cascade).
- **A thread reports no praxis skills** → refused, naming the fix the user makes: praxis enabled for every checkout of the repository, since the account's plugin reaches only the coordinator.
- **No thread answers to the reference** → not-found.
- **Scheduled threads running locally** → unsupported until a trial shows it.
