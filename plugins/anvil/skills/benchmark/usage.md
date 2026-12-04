# benchmark — usage

Run a change to a plugin's skills against the version before it, over the same scenarios several times each, grade both arms, and return a verdict: net improvement, hidden regression, or within noise — regressions first.

## When to use
- You've landed a revise batch large enough that regression risk is real — a change that repairs one scenario can quietly break another, and neither the static audits nor a single dogfood pass will see it. Reach for benchmark when you need *proof* the diff is a net improvement, not a plausible-looking trade you didn't notice.
- You're about to release and want the change vindicated against the version consumers already have, not just confirmed to run.
- This is the heavyweight tier you *opt into*, one rung above dogfood's cheaper single-pass "does it run?" proof — pay its cost when the stakes justify an A/B-with-repeats comparison, not as an always-on gate.

## Examples
`--plugin=<plugin>` — evaluate the working-tree change to the plugin against its pre-change baseline over freshly picked scenarios; the default, full comparison.
`--plugin=<plugin> --skill=<skill> --repeats=5` — narrow to the one skill you changed and run five times per arm for a tighter variance read when the delta looks close to the noise floor.
`--plugin=<plugin> --baseline=<ref>` — compare against an explicit baseline (a release point, an earlier revision) instead of the default pre-change tree.
`--plugin=<plugin> --scenarios=<ref>` — reuse a curated scenario set rather than picking fresh ones — the honest, repeatable path when you're comparing across successive iterations of the same change.
`--plugin=<plugin> --skill=<skill> --against=bare --scenarios=<corpus>` — run the skill's outcome cases with the skill invoked and with no plugin at all, and report whether the skill beats the bare model, with what each arm cost, and whether a plain request reaches the skill.
`--plugin=<plugin> --skill=<skill> --against=prior-executed --scenarios=<corpus>` — run the same outcome cases with the changed skill and with its pre-change version, both invoked in real sessions, and report which does the job better and at what cost; the measured check for a revise batch that changes instructions.
`--plugin=<plugin> --dry-run` — frame the comparison and print the run plan (resolved baseline, target skills, scenarios, repeats per arm); execute nothing.
`--plugin=<plugin> --report=artifact` — render the per-scenario comparison and verdict as a durable, scannable page instead of inline prose; delivery only, the verdict is identical either way.

## Gotchas
- The executed comparisons spend real usage: every run is a full session, two arms times the runs per arm times the cases. It asks your go on the cases (their setup scripts run on your machine), then runs a one-run pilot and asks your go on the projected cost before the full run. Beyond one re-pilot per case to fix what the pilot found, it never runs anything you have not approved.
- Revise can hand it a large batch, and you can run it by hand before a release when there is a prior version to beat; release does not auto-invoke it (a first release has no baseline to compare against).
- Against the prior version, it needs a resolvable baseline or it stops. With no pre-change tree to fetch via the configured version-control capability and no `--baseline` override, there is nothing to compare against and the skill asks rather than inventing one.
- Both arms must see **identical** scenarios, or the delta is meaningless. If the scenario set can't be held fixed across the baseline and the changed arm, the comparison is void.
- Regressions are the headline. A net-positive average can hide a single scenario that got *worse*; the report surfaces regressions first and never lets a cheerful aggregate bury one.
- The executed lanes run real sessions of the host CLI on your machine, sandboxed to a scratch workspace per run, with permissions bypassed inside that sandbox so a plugin can keep its own state. When a session stops to ask its user something before the job is finished, the runner answers with a fixed go-ahead, in both arms alike. The host's plugin-eval harness is not used because it forbids that state.
