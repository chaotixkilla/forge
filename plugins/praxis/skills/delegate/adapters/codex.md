# codex — delegate adapter

Implements the **delegate** capability with the Codex CLI's non-interactive mode: each delegation is one `codex exec` run in the given worktree, returning a result that Codex holds to the schema. The [delegate](../SKILL.md) skill routes and dispatches here. Resolve the current flags with `codex exec --help` before first use rather than from here. Codex needs no praxis installed: the brief points it at the praxis step files it should follow, by absolute path.

## Operations

1. **Run a delegation** — write the result schema to a file, then run, as a background command so the caller is told when it exits:
   `perl -e 'alarm 2700; exec @ARGV' codex exec -C <worktree> --approve-for-me [-m <model>] [-c model_reasoning_effort=<effort>] --output-schema <schema file> -o <result file> --json "<brief>"`
   where `--approve-for-me` runs it in the workspace-write sandbox and takes no `-s` beside it, and the `perl` prefix stops the run at the port's 45-minute bound on any system without `timeout`. The model and effort come from the role's entry in `tools.delegate.roles` when it sets them. The schema and result files live in the worktree's `.praxis-delegate/`. The `--json` event stream carries the run's `thread_id`, the reference's `id`; the result is the `-o` file.
2. **Resume a delegation** — from the reference's worktree, the run's command with `exec resume <thread_id> "<follow-up>"` in place of `exec … "<brief>"`, every other flag the same and the reference's schema file (outside a trusted git directory it also needs `--skip-git-repo-check`).
3. **Read availability** — the newest session file under `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl`: its last `rate_limits` entry gives, for each window, the percent used, its length in minutes and its reset time; report every window. Newest means the latest dated folder, and within it the greatest file name, which carries the session's start time; a file with no `rate_limits` entry is passed over for the next one back, and with none in any file the reading is unknown. The reading's time is that entry's time.

## Failure surface

- **`codex` is not installed, or not signed in** → unavailable.
- **The run stops on a usage limit** → unavailable, with the reset time from its `rate_limits`.
- **No result file, or one that doesn't parse against the schema** → permanent for that run, with the end of the event stream as evidence.
- **The sandbox can't run something the brief asks for** (installing packages, reaching the network, running some test runners) → the result reports it; the caller runs it at the boundary.
- **A thread id the CLI doesn't know** → not-found.
