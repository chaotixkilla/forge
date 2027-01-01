# codex — delegate adapter

The Codex CLI's non-interactive mode: each piece of work is one `codex exec` run in the given worktree. The [delegate](../SKILL.md) skill decides what is handed over and checks what comes back. Read the current flags from `codex exec --help` before first use rather than from here.

## Commands

1. **Run** — write the shape of the answer to a file as a JSON schema, then run, in the background:
   `perl -e 'alarm 2700; exec @ARGV' codex exec -C <worktree> --approve-for-me [-m <model>] [-c model_reasoning_effort=<effort>] --output-schema <schema file> -o <result file> --json "<brief>"`
   where `--approve-for-me` runs it in the workspace-write sandbox and takes no `-s` beside it, and the `perl` prefix stops the run after 45 minutes on any system without `timeout`. A role in `tools.delegate.roles` may set the model and effort as `{executor, model, effort}`. A second reading, which changes nothing, runs with `-s read-only` in place of `--approve-for-me`. The schema and result files live in a temporary folder outside the worktree, so nothing of them ends up in a commit. The `--json` event stream carries the run's `thread_id`; the result is the `-o` file.
2. **Go on in the same thread** — from the same worktree, the run's command with `exec resume <thread_id> "<follow-up>"` in place of `exec … "<brief>"`, every other flag the same (outside a trusted git directory it also needs `--skip-git-repo-check`).
3. **Read what is left of the allowance** — the newest session file under `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl`: its last `rate_limits` entry gives, for each window, the percent used, its length in minutes and its reset time; look at every window. Newest means the latest dated folder, and within it the greatest file name, which carries the session's start time; a file with no `rate_limits` entry is passed over for the next one back, and with none in any file the reading is unknown. The reading's time is that entry's time.

## When it fails

- **`codex` is not installed, or not signed in** → it can't be used; signing in is the user's.
- **The run stops on a usage limit** → the reset time is in its `rate_limits`; its worktree may be partly changed.
- **No result file, or one that doesn't parse against the schema** → the run failed; the end of the event stream says why.
- **The sandbox can't run something the brief asks for** (installing packages, reaching the network, running some test runners) → the result says so; run it here.
- **A thread id the CLI doesn't know** → start a new run with the full brief.
