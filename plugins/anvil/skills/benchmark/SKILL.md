---
name: benchmark
description: Prove whether a change to a target plugin's skill is a net improvement or a hidden regression — run the changed and pre-change versions over the same scenarios, several times each, and compare outcomes with variance; or, executed over outcome cases, whether the skill beats the bare model at all, or whether the changed version beats its baseline in real sessions, with what each costs beside the answer. The heavyweight verification tier beneath dogfood; reach for it before a release, after a revise batch when regression risk is real, or before cutting instructions.
allowed-tools: Read, Glob, Grep, Write, Bash
metadata:
  flags:
    --plugin=<name>: target plugin whose change is being evaluated (required — stop and ask if absent)
    --against=<arm>: prior (default) compares the changed tree with its pre-change version by cold reads; bare runs the plugin against the bare model, no plugin loaded; prior-executed runs the changed tree against its pre-change version, both executed
    --skill=<skill>: narrow to one skill; default is whatever the diff touches
    --baseline=<ref>: override the baseline; default is the pre-change tree (prior) or the plugin's last release (prior-executed)
    --model=<id>: the model both executed arms run on; default is the exact model this session runs on (bare and prior-executed)
    --repeats=<n>: runs per arm — the variance knob; default pinned in signal-vs-noise
    --scenarios=<ref>: reuse a curated scenario set instead of picking fresh
    --report=<fmt>: inline (default) or artifact
    --dry-run: frame the comparison and show the run plan, execute nothing
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

Each numbered step's full procedure lives in the linked phase file — read it, then carry out the step. The phases cite the rules/ craft where it applies.

**Executed lanes.** Each phase carries a section for the executed lanes (`bare`, `prior-executed`), which says what of the phase it replaces.

**A prior-version benchmark, cold or executed, needs a resolvable baseline.** If the plugin has no pre-change version to compare against — no prior release, an untracked tree — there is no delta to take, and benchmark stops rather than fabricate a verdict against nothing. When there is no *before* to beat, prove the version runs with dogfood instead, or measure it against the bare model, which needs no prior.

1. Frame the comparison: resolve the baseline via the configured version-control capability, then fix the one scenario set and the repeat count both arms will share before anything executes; in the executed lanes, review and freeze the outcome cases, then get the maintainer's go on the cases and, after a pilot, on the projected cost  — see [phases/01-frame-the-comparison.md](phases/01-frame-the-comparison.md); leans on [scenario-corpus-discipline](rules/scenario-corpus-discipline.md) and, in the executed lanes, [outcome-cases](rules/outcome-cases.md)
2. Run both arms: delegate execution to dogfood — the two arms are the changed tree and the baseline, and each arm is run N times over the identical scenarios (N the repeat count signal-vs-noise pins, default 3), collecting a log per run; benchmark orchestrates the pairing and the repeats, it does not re-implement the runner; in the executed lanes, the outcome-arms script runs the arms as isolated headless sessions instead, plus a routing pass  — see [phases/02-run-both-arms.md](phases/02-run-both-arms.md); leans on [signal-vs-noise](rules/signal-vs-noise.md)
3. Grade outcomes: recruit the critics as the assertion library (the full roster by default, dropped only where the change cannot reach a concern) against each arm's logs and the diff, and fall back to a blind reading only for the subjective residue no critic covers; in the executed lanes, the cases' own outcome graders grade both arms instead, and the grades a verdict turns on are audited against the session and workspace  — see [phases/03-grade-outcomes.md](phases/03-grade-outcomes.md); leans on [grading-the-ungradable](rules/grading-the-ungradable.md)
4. Aggregate and decide: compare per-scenario outcomes across the repeats with their variance, and classify each scenario as improvement / regression / within-noise / inconclusive against the pinned threshold  — see [phases/04-aggregate-and-decide.md](phases/04-aggregate-and-decide.md); leans on [signal-vs-noise](rules/signal-vs-noise.md)
5. Report and verdict: deliver the net verdict with regressions surfaced first — the one thing an A/B-with-repeats catches that a single pass cannot — backed by the per-scenario evidence  — see [phases/05-report-and-verdict.md](phases/05-report-and-verdict.md)
