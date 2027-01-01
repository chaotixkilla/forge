# Writing a case

A case is a job, the state it starts from, and checks on what comes back. Cases live outside the plugin, in the folder the project already uses for them, or `design/<plugin>/benchmarks/`. Each has its own folder, `<skill>-<job>`: the part before the job is the skill that gets called.

- `case.yaml`: a one-line `description`, and `context: {scaffold_script: setup.sh}`.
- `prompt.md`: frontmatter `max_turns: 40`, `timeout_seconds: 900` and `allowed_tools: [Read, Glob, Grep, Write, Edit, Bash]`, then the request.
- `setup.sh`: builds the starting state in the empty folder it runs in, as a git repository whose last commit is tagged `benchmark-start`; without the tag, a judge can't see what a session wrote. A plugin with settings needs them written here too, in `.claude/<plugin>.json`. Every side starts from the same state.
- `user.json`, when the job needs an answer only the user has: what they would say. The top of `scripts/scripted_user.py` gives its form.
- `graders/<name>.md`: one check each. Frontmatter `type: llm` with the check in words as its body, or `type: command` with a shell script that exits 0 when the check holds, run in the folder the session left.
- `graders/fired.md`: `type: tool_used`, `tool: Skill`, `input_match: '"skill"\s*:\s*"(?:<plugin>:)?<skill>"'`. It records that the skill ran and isn't scored.

**The request** is what a user would type, short, never naming the skill. Real past jobs are best. Don't treat what was shipped at the time as the right answer.

**The checks** judge the result, never the way it was reached. Somebody who did the job well without the skill must be able to pass every one. At least three to a case:

- one property each, that two people would judge the same way;
- the user's own choices that the skill holds, when the request or the project states them;
- what must not happen, such as something invented or a fault reported that isn't one;
- by running it, when the result is code. For tests, by planting a fault in a copy and seeing whether they catch it.

A judge sees the session's replies by default. `focus: {source: file, path: <path>}` shows it a file instead, and `focus: handoff` everything the user is left to read.

Give a check the facts it needs to be right. Before the first run, read each one against a good answer you would accept that is worded differently.
