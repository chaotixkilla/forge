---
name: audit
description: Check a plugin's files for what would break it or shouldn't ship (dead links, wrong names, product names in skills, private or workshop files, an out-of-date catalog, needless loading). Before a release, or when a plugin misbehaves.
metadata:
  flags:
    --plugin=<name>: the plugin to check; every published one when not given
    --fix: also repair what has one clear answer, and leave the rest reported
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

1. **Run the scripts**, in `scripts/` two levels above this skill's folder: `check_contract.py <plugin folder>` for links, names, unreachable files and leftovers, and `measure_context.py <plugin folder>` for what each skill loads. Its limits are a reason to look, not a fault. Don't check by eye what they check.
2. **Read for what they can't see:**
   - **Product names in skills.** A skill or agent says what it needs, never which product, command or service provides it; those belong in `adapters/`. The test: put another product of the same kind in the sentence. If the sentence stops making sense, it is a fault. The tools an agent is granted, names in a config template, and a cited source are fine. A real product in an example the user would copy is a fault.
   - **What ships.** Everything in the plugin's folder is installed with it. A file belongs there only if somebody using the plugin needs it: a script a skill runs does; notes, tests, benchmark cases, filled-in settings and secrets don't. A shipped file never points at one that isn't shipped. A misplaced file is moved out, since nothing can be excluded.
   - **The catalog.** Each entry points at exactly the plugin's own folder, with the same name and version as its manifest. Say outright that each plugin marked as in development (the *Status* line in its README) is absent from it. A finished plugin with no mark and no entry is a question for the user, not a fault.
   - **The settings.** Each flag a skill describes is one it acts on, and the other way round. A connection is declared by the skill that uses it directly, and by no other.
   - **Choosing between skills.** Two descriptions that would both claim the same request.
   - **Weight.** Text always loaded, or loaded by most runs, that few of them need.
3. **Report** the worst first: what could harm someone who installs it (a secret, unfinished work in the catalog), then what stops something working, then the rest. For each, the file and line, what happens because of it, and the fix. Say what you checked and found clean. A doubt you couldn't settle is reported as one.

Change nothing without `--fix`. With it, run the scripts again afterwards.
