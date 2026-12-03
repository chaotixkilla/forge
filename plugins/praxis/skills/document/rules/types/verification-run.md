# Verification run

A hands-on run of an application's flows, told scenario by scenario, each with the evidence that proves it in place.

**Reader and question.** Reviewer and decider: "for each thing this run set out to prove, how was it tried, what happened, and does it hold?"

**Page.** `own page`

## Membership

A verify step's result that its caller hands to be filed as a report a reader reads on its own, under the task the run serves, rather than as one step's result in a round, which the scratchpad holds ([scratchpad](scratchpad.md)). Its subject is the run, named by the head it drove, so a task files one page per head driven, and a run repeated at the same head updates that page. (basis: field findings, 2026-11-27 — a pass/fail ledger with a separate gallery of screenshots was rewritten twice as a walkthrough)

## Items

**Scenario `SCN`.** One graded unit of the run, as [verdict-scale](../../../verify/rules/verdict-scale.md) defines it: a flow, a flow as a persona, or a requirement under a run from the spec.
- Fields: `run` text, the page's subject; `order` number, its place in the run; `aim` text, the claim it sets out to prove; `method` text, the entry point, the starting state and the interactions in order; `expected` text, the effect each step claims and the layer it shows at; `observed` text, what the drive record shows at that layer, quoted from it; `result` enum `holds`, `fails`, `unsettled`, `not checked` ([results-and-certainty](../../../../craft/evidence/results-and-certainty.md)); `why` text, the reading that turns the observation into the result, and for `not checked` the reason, with any environment repair that touched only this scenario.
- Body: its evidence in place, after the observation it backs, in the order of the steps: each capture an image block whose caption names the step it proves, and for a scenario driven through an API, its request and response as a code block.
- Granularity: one graded unit. Several steps of one flow are one scenario.
- Change regime: `baseline`.
- Agreement: `none`.

## Sections

1. **What did the run show?** Always. Prose: the headline result with the scenarios it covers, the environment with its repairs, and how many scenarios hold, fail, are unsettled and weren't checked, as the verify step words them.
2. **Did each scenario hold?** Always. Every `SCN` in `order`, each as its own block from its fields and body: its aim, then how it was run, what was expected, what was observed, its result with its why, and its evidence in place. A failing scenario's finding, with its reproduction and named hand-off, follows its why.
3. **What wasn't checked?** When any unit wasn't driven or any scenario is `not checked`. A list: each unit with its reason.
4. **How was the friction?** When the run reported usability findings. A list, each with its step and its anchor, never graded.

## Checks

- *Computed:*
  - every `SCN` with `run` is page subject has `aim`, `method`, `expected`, `observed` and `result`, and a `not checked` one has `why`;
  - each whose `result` isn't `not checked` has at least one capture or code block in its body, or one evidence entry;
  - the headline's counts equal those scenarios by `result`.
- *Judgment:*
  - a result read from more than was observed, such as a success message taken for the effect ([observation-over-inference](../../../../craft/evidence/observation-over-inference.md));
  - an observation paraphrased rather than quoted;
  - a capture placed away from the scenario it proves, or proving a different step than its caption names;
  - an aim that names no claim, so nothing could make the scenario fail.

## Minimum form

The headline `not checked` with why, and "no scenario driven yet".
