---
name: new-plugin
description: Start a new Claude Code plugin: settle what it is for, which few skills it begins with and whether it needs settings, then lay down its files. It isn't added to the catalog.
metadata:
  flags:
    --name=<name>: the plugin's name; proposed when not given
    --dry-run: show the plan and write nothing
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

1. **Settle what it is for.** One area of work, what it won't cover, and who uses it. If an existing plugin, or one skill, would do, say so.
2. **Choose the first skills.** As few as cover the jobs the user will really bring in the first weeks, each a result somebody would ask for by itself. Name the ones left for later without building them. Something that only happens inside another skill's job is part of that skill.
3. **Decide whether it needs settings.** Only when it connects to something each user picks for themselves, such as a tracker. Then it gets a settings template and one skill that fills it in, writing `.claude/<plugin>.json` in the user's project. When in doubt, no settings.
4. **Show the plan** and wait for the user's answer: the purpose, the skills in a line each, what was left out, and the settings if any. `--dry-run` ends here.
5. **Lay it down** in `plugins/<name>/`, or where the project keeps its plugins:
   - `.claude-plugin/plugin.json` with name, description, version `0.1.0` and author, and `.claude-plugin/anvil.json` holding the current standard, `{"standard": 1}`;
   - `README.md`: what it does, how to install it, its skills, and the line *Status: in development, not in the catalog until released*;
   - the feedback switch every plugin is born with, as [feedback.md](feedback.md) says;
   - nothing for later: no empty folders and no spare parts.
6. **Write the skills** one at a time through [build](../build/SKILL.md), the most used first.
7. **Report** what exists, how to try it (`claude --plugin-dir <folder>`), the feedback switch, what is left for later, and that [release](../release/SKILL.md) is what puts it in the catalog.
