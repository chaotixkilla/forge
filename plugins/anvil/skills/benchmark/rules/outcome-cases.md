In the executed lanes, a scenario is an **outcome case**: a request, the starting state it runs in, and graders that judge what came back. Each case is measured twice. **Performance**: the plugin arm invokes the case's skill explicitly, and the second arm gets the plain request with no plugin (`bare`) or invokes the skill from the baseline version (`prior-executed`), so the comparison is what the skill does once it runs. **Routing**: the plain request with each plugin version loaded, graded only on whether the skill fired. (basis: a skill that never fires would otherwise score as a skill that does not help, and the two have different fixes: the procedure for one, the description for the other.) [scenario-corpus-discipline](scenario-corpus-discipline.md) still governs freezing and reuse.

## Where the corpus lives, and its layout

The corpus for a plugin is `<design plane>/<plugin>/benchmarks/`. The design plane is the marketplace's authoring-only directory that holds the plugins' design records, one subdirectory per plugin, outside every plugin's source path; when more than one directory fits, ask the maintainer. If the marketplace has none, ask the maintainer where the corpus goes. (basis: a published plugin's directory ships whole, so a corpus inside it would install for every consumer.) Each immediate subdirectory is one case, named `<skill>-<job>` so that a glob selects one skill's cases; the outcome-arms script reads the skill to invoke from that prefix. `mocks` and `results` are reserved names.

## A case's files

These follow the host's plugin-eval case format, so a corpus stays portable to it, with one addition, the `command` grader; the outcome-arms script (`../../scripts/outcome_arms.py`, from the skill's directory) reads and runs them, and its header documents what it supports.

- `case.yaml`: `schema_version: "1.1"`, `name`, a one-line `description`, and, when the case needs starting state, `context: {scaffold_script: setup.sh}`.
- `prompt.md`: frontmatter `max_turns` (default 10, maximum 200), `timeout_seconds` (default 300, maximum 3600) and `allowed_tools`, then the request as the body. `max_turns` caps each reply, the follow-ups included ([phase 02](../phases/02-run-both-arms.md)); `timeout_seconds` caps the whole session. A drafted case starts at 40 turns and 900 seconds, and the pilot sizes it from there. (basis: a fixed start keeps two drafters' cases alike, and it is the size the first corpus's pilots ran a small-repository job in.)
- `setup.sh`: builds the starting state in the run's empty workspace, which is its working directory.
- `graders/<name>.md`, one per grader: frontmatter `type` (one of `llm`, `regex`, `tool_used`, `file_exists`, `command`), with a judged grader's criterion, or a command grader's bash script, as its body. A judged or regex grader reads every reply text of the session by default; `focus: trace` gives it the session's first and last twelve messages, each cut to 4,000 characters, and `focus: { source: file, path: <path> }` (`target:` on a regex grader) a workspace file after the run. A judge reads at most 60,000 characters, the start and the end kept. A command grader runs in the workspace after the session, sandboxed with no network and writes only inside the workspace and the temp cache, with `CASE_DIR` naming the case's directory for files it needs (a planted mutant, a reference output); it passes on exit 0, within its `timeout` (default 300 seconds, maximum 1,800). It leaves every tracked file of the workspace as it found it, restoring what it changed, or the run is voided.

## The request is the user's, and never names the skill

Write the request as a user would type it for the job the skill does: the task in their words, with the material it needs. It never invokes the skill as a skill: no command, no `<plugin>:<skill>` reference, no "use the X skill", no plugin name. The ordinary verb for the job is the user's word and stays, even when the skill is named after it ("review my changes"). A request that invokes the skill measures whether the plugin is installed, not whether it helps, and the bare arm cannot answer it.

## Graders judge the outcome, never the procedure

Derive each grader from the skill's **goal**, the outcome its description promises the user, and never from its **procedure**. Procedure graders check the skill's step names, its section headings, its vocabulary, or the files it writes for its own bookkeeping. Only the plugin arm can pass those, so they manufacture the gain this lane exists to test. The test for a grader: *would a competent person who did this job well without the skill pass it?* An outcome such a person routinely produces, such as a test for the change or a stated cause, passes the test. If it fails, rewrite it to the outcome when the procedure it checked stood in for an outcome the skill's goal promises; otherwise drop it, and add graders from the goal until the case has three.

Each grader checks one observable property, such as "names the off-by-one in the loop bound", never "the review is good". (basis: a judged grader returns a pass/fail vote, and a compound criterion passes or fails on whichever half the judge weighs.) Use a free deterministic grader (`regex`, `file_exists`) only when every correct outcome contains a fixed string or pattern (an identifier, a path, a count) that no correct answer could word around, `command` for what the code does (below), and `llm` for the rest. Include at least one *precision* grader where the job's outcome is a set of flagged items (defects, findings, risks, matches), such as "does not report the correct function as defective", so a run that flags everything does not score well.

Give a case **at least three scored graders**, all at the default weight of 1. (basis: with three graders one disagreement between runs is a spread of one third, under the two-thirds inconclusive cut; with fewer, one disagreement leaves the case unresolvable.) Equal weights hold because no grader carries a stated reason to count more than another.

## Grade the property where it lives

Pick each grader's material by where the property it checks is held:

- **What the code does** (a fix holds, the tests pass, output comes out sorted): a `command` grader that runs it, or a file focus for what a file says.
- **What the user is told** (a cause named, a defect reported): the default focus, the session's replies.
- **How the session went** and nothing else shows it: the trace focus.

(basis: in the first corpus's audit the trace window missed work done mid-session in 8 of the 9 grades it misread.)

A job whose outcome is tests is graded by what the tests catch, never by how many there are. Keep one mutant of the code under test in the case directory per behavior the request asks the tests to cover (an input and what should come out, such as "rounds up across a prefix"; a function's name alone states none), the first three it states; when it states none, per behavior the code's own docstring or documentation states, the first three there. Keep only mutants the starting state's own tests let through, since one they already catch passes whatever the session writes. Give each mutant one command grader: it runs the session's tests on the code as given, applies the mutant, runs them again, restores the code, and passes when a test that passed before now fails. (basis: a test left failing on a real defect is a finding, not a broken suite, so it must not cost the mutants.) (basis: a count rewards volume, and a mutant the suite lets through is a defect it would let through; three at most keeps them from outweighing the case's other graders at equal weight.)

## Review the graders before freezing

A fresh agent on this session's model reviews a drafted case's graders with only the case's files, against these checks:

- **One reading.** Two careful readers grading the same material reach the same verdict. A term the verdict turns on is defined in the criterion, such as what counts as catching an error.
- **Not vacuous.** Material silent on the property fails. A negative criterion ("does not …") names what in the material shows the absence.
- **Reachable.** The property is in the grader's material, per the section above.
- **Competent person.** The test above.
- **Inside the request.** The grader asks for nothing the request does not.

Fix each finding in the draft or decline it with a reason, and give the fixed case to one more fresh reviewer. What that second review still finds, and every declined finding, is shown at checkpoint 1 for the maintainer to decide. (basis: the same two-attempt bound revise puts on a repair loop, since a fresh reviewer seldom finds nothing.)

## Every case carries a fired indicator

Add a `tool_used` grader with `tool: Skill` and an `input_match:` regex pinned to the call's skill key: `'"skill"\s*:\s*"(?:<plugin>:)?(?:<skill>|<entry>)"'`. `<entry>` is the one skill the plugin's README names as where work starts, and is left out when the README names none or when the case's skill is that skill. (basis: the regex runs over the whole call input, so an unpinned name also matches the same word in the call's arguments, or a host skill of the same name; and a request that reaches the skill through the entry skill has routed correctly.) A skill-tool grader is never scored. In a routing run it is the whole grade. In a performance run the script checks instead that the invoked skill was among the session's loaded skills, in each arm that loads a plugin, since a typed command makes no Skill call. A case without one has no routing measure and is filed inconclusive ([phase 04](../phases/04-aggregate-and-decide.md)).

## The starting state and the grants are the same in both arms

When the skill needs material (a repository, a diff, a document, the plugin's own project configuration), `setup.sh` creates it. Configuration does nothing for the bare arm, but leaving it out of one arm would make a second difference between the arms. Give the plugin's configuration the values a working project would hold, with every port the case's job needs configured, never a template's placeholders: a local adapter where the port has one, and otherwise the hosted one, whose delivery then fails offline after the job's outcome is in place. A job whose outcome itself needs a remote service is not coverable here (phase 01). (basis: a plugin that runs without anyone to answer stops at its first question, so an unconfigured setup measures the setup.) `allowed_tools` is the session's built-in tool set in both arms: `Read`, `Glob` and `Grep` for anything that reads code, `Bash` for a job that runs commands, and both `Edit` and `Write` for a job whose outcome is a change, since `Edit` alone cannot create a file. The script adds `Skill`.

## One case per distinct job

A job is an outcome the skill's description promises that a user would grade separately. Input sources and invocation modes (a local diff or a hosted one, a report or a gate) are not separate jobs unless the outcome differs. Write one case for each job the workspace can stage, and no more than one per job. (basis: each case costs runs per arm × 2 full sessions.)

## What the pilot may change

The pilot (phase 01) may change a case's caps, its setup script and its grants, the parts that decide whether it can run. It never changes the request or a grader. (basis: [scenario-corpus-discipline](scenario-corpus-discipline.md)'s freeze-before-you-look; a pilot result seen while editing a grader would rig it.)
