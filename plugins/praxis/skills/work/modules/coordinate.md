# coordinate (`--coordinate`)

Activated by `--coordinate`, or by a yes to [offer-to-coordinate](../rules/offer-to-coordinate.md), referenced from there.

Under this module this session builds none of the round's units: worker sessions build them, each running [worker](worker.md), started, read and resumed through [coordination](../../coordination/SKILL.md). It is the round's only filer and only merger. A piece that can't go on is reported to the user; work isn't moved between workers mid-round. (basis: maintainer, 2026-11-19, rebalancing left out of scope)

## Start the round

Number the pieces 1 to N in the round's unit order; piece n is `<key>-p<n>` to coordination, as its unit, its worker's name and its task key, while the round's units keep their own ids, which its brief lists. Then:
1. Commit the task branch, and run every piece's test routine on it: this is the first passing run each merge is measured against, and a test failing here is noted as failing before the round.
2. Read each executor's availability through [delegate](../../delegate/SKILL.md), and tell the user the round uses about N+1 sessions' usage, and which roles go to which executor.
3. For each piece in order, up to the capacity coordination reports, the rest starting in order as earlier workers end: where the host makes no worktree, cut its branch `<task branch>-p<n>` at the task branch's local head itself, and make its worktree on that branch as it is through [workspace](../../workspace/SKILL.md), keyed by the worker's name; then start its worker through coordination with its brief:
   - the line `work --task=<key>-p<n> --worker-of=<key>`, and the act;
   - its units by id, with the parts of the round's brief they need, and the act's per-unit steps to run for them;
   - the files it may change, each shared file named as shared with the pieces that share it;
   - its test routine: the test commands the plan names for its units, else those of the CI jobs scoped to paths its files are under, else the project's whole test command; which one each piece got is written in the round's plan;
   - the project's commit rule;
   - the role of each step of its units that can be delegated, named by its key in `tools.delegate.roles`, else by delegate's default names (`develop.implement`, and `review.counter` for a counter-review): a step with a role goes through delegate, whose role map chooses the executor, whatever the step's size. (basis: maintainer, 2026-12-03 — a worker that judged a step too small to delegate departed from the role map unsaid)
4. Write the round's plan, with each piece's worker and its baseline test results, to the coordinator record through coordination's update of its state; record the workers in the act marker's `coordinating`; and set `waiting` to `messages` on the row of each step the workers run, until its piece is accepted.
5. Wait without polling: on a host whose coordinator is woken when a worker stops, end the turn; otherwise watch the round's results with the harness's monitor where it has one, which wakes this session when a result is written, and without one end the turn telling the user that nothing will wake it and to ask for the overview.

## Every turn

Before saying anything about the round, render the overview through coordination, and end the turn by putting the next decision through it when one is queued. A worker the overview shows paused or answered is resumed through coordination with that reason, which settles the timing. Then, in what the turn says or does:
- **Running is said only after a check.** A worker's state is the overview's, with its age; never from memory.
- **CI is watched only through the [ci](../../ci/SKILL.md) port;** settled means at least one check reported and a known merge state.
- **Ready means mergeable** against the base and the integration line, and green, checked just before any ready message or review request.
- **A stack is pushed or re-run in waves**, the lower half first, each settled before the next.
- **An answer about how the code behaves cites the code it read.**
- **Every ask is a card** through coordination, one per turn unless the user asked for batching; never a list kept in the conversation.

(basis: field reports 2026-11-30 and 2026-12-02, ratified as the reliability rules)

## Decide

A call the coordinator makes that changes an interface, a data model or a requirement between pieces is filed as a `proposed` decision, its body opening "Proposed by the coordinating session", its decider the scope source's decider when it departs from the source, else the task's outside decider when it is tier 1, else, or with neither, the user; the workers build on it as proposed while the user is told. It is raised as a coordinator card when the next brief or send-back depends on it; a card never gates a worker's own action. (basis: field findings, 2026-11-25)

## Accept a result

When a worker's status is done, collect its result and check it here, in this order; the first that fails returns the task branch to before the merge, records the send-back through coordination with the failure, and resumes the worker with it:
1. **Merge** the worker's branch at the result's last commit into the task branch, as a merge commit naming the piece and its units. A conflict is resolved here, shared files included, and filed as a finding of the round.
2. **Names.** In each code file the merge changes, its top-level definitions (functions, classes, variables and constants defined at module level, or at the top level of the file where the language has no modules) against those the task branch defines in the same file or the files sharing its namespace. A name defined twice, the second not said by the brief to replace the first, fails, and goes back to the worker whose commit merged later. Worker names never carry a piece's mark into the product's code. (basis: maintainer, 2026-11-19)
3. **Tests.** Every piece's test routine, by its commands. A test that passed on the task branch's latest passing run, the round's first or the one after its latest accepted merge, and fails now fails the merge; a test the worker added fails it when it fails; one failing before the round never does. (basis: derived from the round's first passing run)
4. **Lint and start**, after a merge whose conflicts were resolved here, or whose piece changed a shared file or lists `resolved_conflicts`, since workers resolve conflicts while rebasing: the project's lint, and an import or start of the app, or, for a project with no app, the build or import check its CI names; with neither, skipped and said. (routed to maintainer: a library's build stands in for the start; the check exists to catch a broken resolution)

When all pass, record the acceptance through coordination, end the worker, file its result through [document](../../document/SKILL.md) once per unit and step it covers, labelled with its piece, and record each of those steps' outcomes on this session's marker. Every filing this session makes during the round carries the round's [coordinated-round](../../document/rules/types/coordinated-round.md) page, its pieces as the overview last read them and each accepted merge with its commit and time; when it lands, write the page's link and the filing's time to the coordinator record's `page` through coordination's update of its state. A filing that fails leaves the merged pieces behind on the page until one lands. A unit is `done` once its piece is accepted.

## Close out once

When every piece is accepted:
- run the act's steps that follow its per-unit ones, and [close-out](../phases/04-close-out.md) once, delivering the round as one review request from the task branch, its units listed in unit order (basis: maintainer, 2026-11-19, one request, since units built in parallel merge interleaved);
- file who built which piece and each merge with its commit, in the round's task history;
- once the review request is open (until then, the close-out says the teardown is pending, and does it when the request opens), through workspace, with the task branch as the integration line, tear each piece's environment down and remove its worktree; delete its merged `-p<n>` branch; remove its act marker and runs folder.
