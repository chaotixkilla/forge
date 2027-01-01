# praxis

> Ask for engineering work in a few words and get it back finished: built, checked, recorded and explained.

[![version](https://img.shields.io/github/v/tag/chaotixkilla/forge?filter=praxis-v*&sort=semver&label=version&color=1f6feb)](https://github.com/chaotixkilla/forge/releases?q=praxis)
[![license: MIT](https://img.shields.io/badge/license-MIT-3fb950)](https://github.com/chaotixkilla/forge/blob/main/LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-6E56CF)](https://docs.claude.com/en/docs/claude-code)

**praxis is a set of skills that let one engineer hand over whole pieces of work.** You say what you
want in a sentence. praxis reads the project, does the work to a standard that holds up in review,
asks only when a wrong guess would be expensive, and tells you what you now have.

- **The whole job.** Building, fixing, reviewing, shipping, investigating, handling an incident,
  writing it up for the people who need to know.
- **The same request takes the same route.** Understand, plan, do, finish: how much each step needs
  follows the work, never whether it happens.
- **Nothing gets lost.** Each task keeps a short record of what was asked, decided, checked and left
  undone, so any later session can carry on from "now the letters" or answer "where do we stand?".
- **Your tools, not ours.** Version control, CI, trackers, telemetry, chat and document stores are
  reached through **ports**, so the work is the same whichever you use.

## Install

```
/plugin marketplace add chaotixkilla/forge
/plugin install praxis@forge
```

praxis works in git repositories: git is its local version-control layer, used directly rather than through a port.

Then configure your project once:

```
/praxis:init
```

`init` detects your remotes and connected backends, proposes a per-capability setup, and writes a
per-project `.claude/praxis.json`. Any skill also offers to configure a backend the first time it
needs one — so you can start immediately and set things up as you go.

## Start here: `work`

```
/praxis:work add rate limiting to the export endpoint
/praxis:work checkout is failing for EU users
/praxis:work now ship it
```

In a project where praxis is set up you don't need the command: ask in plain words and sessions use
it by themselves. A finished task leaves commits on a branch of its own, a record, and a report that
leads with the outcome. It is pushed, merged or released only when you ask.

## Where things stand: `status`

Ask "where do we stand?" in any session. `status` reads every task's record, checks it against the
branches and review requests, and answers in one shape: what needs you, what is under way, what is
finished, what hasn't started. It offers to clear worktrees whose work has landed.

Records are kept in the memory folder Claude Code has for the project on your machine, outside the
repository. Teammates see your commits and whatever you publish.

## The other skills

`work` builds, restructures, tries things out and splits a job into pieces itself. It calls the skills
below as it needs them, and you can run any of them on its own.

| to… | use |
|---|---|
| judge a change | `review`, `security-review` |
| find a cause | `debug` |
| handle a live problem | `triage`, `mitigate` |
| get a change merged and out | `land`, `roll-out` |
| move a dependency | `upgrade` |
| understand an area, settle what to build, design it | `understand`, `spec`, `plan` |
| test a change, or drive the running app | `test`, `verify` |
| answer a question from outside sources | `deep-research` |
| write a document or a message | `document`, `communicate` |
| split a large job, or hand a piece to Codex | `coordination`, `delegate` |

Underneath sit the ports (`vcs`, `ci`, `telemetry`, `communication`, `project-mgmt`, `knowledge`,
`artifacts`, `workspace`). You rarely call those yourself.
When praxis has no adapter for a tool you use, `learn-adapter` works one out for you.

## Hooks

In a project with praxis settings, one hook runs. At session start it tells the session to use praxis for
engineering work, states how you want code comments written, points to records an older praxis left, and
says once when praxis has been updated since `init` last ran.

## Configuration

praxis prefers backends that store **no credential**:

- **A connected MCP server** (e.g. GitHub or Slack) — rides your existing authorization, stores nothing.
- **An authenticated CLI** on your machine — reuses the ambient session, no stored token.
- **A local filesystem root** — for knowledge and artifacts, no auth; the artifacts default.
- **A tool the harness provides** — for artifacts published as claude.ai pages, through your own signed-in account; no stored token.
- **`api` (last resort)** — the only transport needing a token; it goes into Claude Code's secure
  per-user store, never into the committed project config.

Knowledge can come from several sources at once — an older platform you never migrated off, a
company-wide space beside engineering's — and praxis reads them all. praxis writes to one **artifacts
home** by default. Configure an **audience space** for non-engineering readers and praxis writes
there only when you ask for something for one: "write this up for the PM".

To confirm a repository is set up, run `init --check`. It changes nothing, and checks that praxis
can read its config, find its state folders and commit there without a prompt, signing included.

## License

[MIT](https://github.com/chaotixkilla/forge/blob/main/LICENSE) © Sérgio Salgado
