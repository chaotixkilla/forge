---
name: benchmark
description: Measure whether a skill helps, by running the same jobs with plain Claude, the skill, and its earlier version, and comparing results and cost. For proving a change, or deciding whether a skill should exist.
metadata:
  flags:
    --plugin=<name>: the plugin to measure; asked for when it isn't clear
    --skill=<name>: the skill to measure; what has changed since the last release when not given
    --against=<bare|old|both>: what to compare with; both when an earlier version exists, else plain Claude
    --runs=<n>: runs of each job for each side, 3 by default
    --dry-run: show the jobs, the checks and the likely cost, and start no session
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

The question is always what the user gets with the skill that they wouldn't get without it, and at what cost.

## 1. Choose the jobs

Use the plugin's saved cases when they fit. Otherwise write two or three, following [cases.md](cases.md), and include one that nobody looked at while writing the skill. Write down what would count as better, the same and worse before anything runs, and don't move it afterwards.

Tell the user the jobs, how many sessions that makes, the most it may cost, and that the jobs' setup scripts run on this machine, and get a yes unless they have already agreed. `--dry-run` ends here.

## 2. Run them

`scripts/outcome_arms.py` in this plugin does the running; `--help` and the notes at its top explain it. Its folder is two levels above this skill's. For plain Claude alone:

`python3 <script> run --plugin-dir <plugin folder> --cases <cases folder> --case <names> --measure screen --runs <n> --model <the model this session runs on> --judge-model sonnet --max-cost-usd <limit> --scaffold --out <new folder outside the plugin>`

`--measure performance` runs the skill beside plain Claude, or beside the version given with `--baseline-dir`. `--measure reach` runs the skill alone, and `--measure routing` shows whether a plain request reaches it. Export an earlier version from version control into a temporary folder. A comparison with both takes two calls, each with its own `--out`, and plain Claude is run once.

It can take longer than a command may, so run it in the background and wait for it to end. The results are in `result.json` and `runs/` under `--out`, where `without` is whichever side the skill was compared with. If it can't run here, say so and stop: reading the skill and guessing is not a measurement.

## 3. Check before believing

Read at least one result from each side in full, and every result that failed a check. A surprising score, or the same for everyone, is a reason to suspect the check first. Correct a wrong check and apply it yourself to the saved runs of every side, never one side only. Leave out runs broken by the machine, and say so.

Look for what no check asked: something invented, a job left half done, length nobody needs, something the user would have to redo.

Two or three runs show only large differences. Call a difference real when it holds in most runs, and otherwise call it a tie. When every side passes everything, the jobs show that nothing was lost, not that the skill helps.

## 4. Report

The answer first: keep it, change it, or remove it. Then a table with one row for each job, giving failed checks and cost per run for each side; what the skill adds and what it makes worse, each with an example from a run; the checks you corrected; and what wasn't tried. A tie with plain Claude means recommending removal, unless the skill holds a choice of the user's that the jobs didn't test.

Save the jobs, and the results in the plugin's design notes when it has them.
