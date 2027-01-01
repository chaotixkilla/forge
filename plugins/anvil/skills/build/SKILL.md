---
name: build
description: Create, change, repair or remove a skill or another part of a Claude Code plugin (an adapter, agent, hook or shared file). For any work on what a plugin says or how it is laid out.
metadata:
  flags:
    --plugin=<name>: the plugin to work on; asked for when neither the request nor the project settles it
    --from=<ref>: notes, a transcript, findings or feedback to work from
    --measure: run the result beside plain Claude, and beside the old version when there is one, without being asked again
    --dry-run: say what would be built, changed or removed and why, and write nothing
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

A skill is worth having when Claude does the job better with it than without it. Claude already knows most crafts, so a page holds what it can't know: the user's own choices, the facts of their project, and habits that runs have shown it gets wrong.

1. **Settle it.** Read what the plugin has and change what covers the job already before adding anything. For complaints, find the cause behind each, and say which you won't act on and why. If plain Claude would do as well, say so before building. `--dry-run` ends here.
2. **Write one page** in the user's terms, general enough for the next job and not only the one at hand: a mistake somebody saw is evidence of a habit, never the instruction itself. When you change a page, look first for what to take out. A second file is only for what some runs need and others don't.
3. **Try it** on a copy, on an ordinary job and an awkward one, and fix what goes wrong. Give a page that many people or other skills will depend on to the [cold-reader](../../agents/critics/cold-reader.md), once.
4. **Check the files** with `check_contract.py <plugin folder>`, in `scripts/` two levels above this skill's folder.
5. **Offer to measure it** through [benchmark](../benchmark/SKILL.md) when it is in doubt whether the skill helps, or it will be used a lot, saying about what that costs. `--measure` does it at once. Take out what turns out not to help.
6. **Report** what the user now has and how to try it, what you decided for them, how it was tried, and that it hasn't been compared with plain Claude if it hasn't. Commit or release only when asked.

**What the format requires:**

- A skill is `skills/<name>/SKILL.md`: lowercase words joined by hyphens, the same name in the frontmatter. Its `description` says what it does and when to use it, in words that tell it apart from the plugin's other skills, because that line is all Claude sees when choosing. A skill that only other skills use, by linking to it, is kept out of that list with `disable-model-invocation: true`.
- Flags are declared under `metadata.flags`. Beside the page, and linked from it, `usage.md` tells a person when to use it, what to use instead, examples, and what may surprise them. Where the plugin has a feedback file (`craft/upkeep/`), the page ends with a link to it, as its other skills do.
- Another file is loaded only through a relative markdown link to it. An agent can't follow links, so its own file says everything it needs.
- Skills say what they need ("the configured tracker"), never which product provides it. The product's name and its commands go in `adapters/<provider>.md` under the one skill that owns that connection, and the others call that skill. That skill declares `metadata.config_requires`: `{key: tools.<capability>, if_missing: <what the page does without it: guide, degrade or block>}`, and its page does what that says.
- An agent is `agents/<kind>/<name>.md`, given only the tools it needs.
- A hook is registered in `hooks/hooks.json`, finds its script through `${CLAUDE_PLUGIN_ROOT}`, and lets the session carry on when it fails.
- Everything in a plugin's folder is installed with it. Notes, tests and benchmark cases live outside it.
