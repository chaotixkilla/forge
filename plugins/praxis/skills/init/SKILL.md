---
name: init
description: Set praxis up in this project, or review its setup.
metadata:
  flags:
    --phase=<name>: do one part only, a capability by its key in the settings (such as vcs or project_mgmt), `tools` or `team` (a phase input, not a behavior module)
    --guide: explain every entry and confirm even the sure ones (a phase input, not a behavior module)
    --degrade: ask nothing; fill in what is certain and switch the rest off (a phase input, not a behavior module)
    --dry-run: show the settings that would be written, and write nothing (a phase input, not a behavior module)
    --check: only check that praxis can work here, and change nothing (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

praxis reads `.claude/praxis.json` to know which tools a project uses and who works on it. The setup is good when every entry is true, the user has seen it, and it took them as few answers as possible. `${CLAUDE_PLUGIN_ROOT}/config.template.json` is its shape. A value there like `a | b` is a menu to choose from, never something to write. Add no keys of your own.

`--check` does only what [check.md](check.md) says.

1. **Look first.** Read what already answers the questions: the git remote and identity, the CI files, the container setup, the commands installed here, the tools connected to this session, and what the user has said. Don't call a tool to see whether it answers; its first use will show that. When there are settings already, or the project's instructions or memory mention praxis, follow [review.md](review.md) too. When the project runs in containers, or could, follow [workspace.md](workspace.md).
2. **Put everything to the user at once:** what you found for each capability and where you found it, and a question only for what you couldn't find, with the answer you recommend. What one sign settles, such as the remote's host, is a proposal to glance at. What only hints is a question: a connected tool exists, which doesn't say that this project uses it, or for what. A capability the project doesn't use is switched off, with `provider: null` and the rest empty, and that is a proper answer.
3. **Write it** once they have answered, to `.claude/praxis.json` in the main checkout, even from a worktree: the parent of the folder that `git rev-parse --git-common-dir` gives when that folder is called `.git`, otherwise the session's project folder. Keep the template's `version`, and set `praxis_version` to the installed one, from `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json`. Write nothing while an entry in use lacks something it needs or still holds a menu: say which and ask.
4. **Keep it out of git.** The settings and `.claude/praxis/` belong to one developer, not to the project. When `git check-ignore` says that either isn't ignored, offer to add `**/.claude/praxis.json` or `**/.claude/praxis/` to the user's global ignore file, and never edit the project's `.gitignore`. When the settings are already tracked, say so and give `git rm --cached .claude/praxis.json` for the user to run, since it removes the file for everybody who pulls.
5. **Report** where the file is, what is on, what is off, and what is left for the user: a tool to connect, a token to enter, something to create. Say that no connection was tried.

**The entries**

- **How a tool is reached** (`transport`). Prefer the ways that store nothing: a tool Claude Code has itself (`harness`), a connector (`mcp`), a command already signed in (`cli`), a folder (`fs`). `api` comes last, because the user then has to store a token. Choose one that the port's adapter supports (`skills/<port>/adapters/`). When praxis has no adapter for the tool, write it all the same and say that praxis will work the tool out at first use.
- **Secrets never go in the file.** `secret_ref` stays empty unless praxis itself has to hand over a fixed key: always with `api`, and with a connector only when it has no sign-in of its own. Then it is `<capability>_token`, and the user enters the value in praxis's own settings in Claude Code. Never ask for a token or repeat one. A capability has one such key, so only one of its sources or spaces can need it. A connector that isn't signed in yet needs signing in, not a key.
- **knowledge:** one source for each place the project's documents live, often more than one. Each needs its own `name` (not `artifacts-home`) and a `root` to read from. Ask what it holds and whether it is current, for its `note`.
- **artifacts:** where documents go. Propose `local`, in `.claude/praxis/docs/`. Ask once whether readers outside engineering need a place of their own; each such space needs a `name`, a `destination` and who it is `for`. Without one, `audiences` is empty.
- **project_mgmt** needs the `project_key`. **communication** may name a channel for general news and one for incidents; praxis posts nowhere else without asking. **delegate** names the kinds of work another coding tool takes unasked; ask only when its command is installed, and recommend none.
- **me, team:** propose the user from the git identity, and ask who else matters, what each looks after and who reviews. Look their names up in the connected tools and confirm each; when two people fit, ask. A person is written with every field, though they may lack a name in some tool. An empty team is fine.
- **output:** keep what is there, or the template's.

Only record where things are. Never create, move or rename anything in the user's tools to make an entry fit; say what they need to do.

**The other ways to run it**

- `--phase`, or `init:<capability>` as other skills call it: change that part of an existing file and nothing else, versions included, with no review and no look at git's ignore rules. Without a file, say that the full setup comes first.
- `--degrade`: write what one sign settles, switch off every entry that would need an answer, leave the team empty, and keep all that an existing file has. Offer nothing and edit nothing else.
- `--guide`: explain what each entry is for and what the choices mean, confirm all of them, and go through `output` too ([report-style-settings](../../craft/writing/report-style-settings.md)). It can't go with `--degrade`; ask which they meant.
- `--dry-run`: show the whole file, what you would ask, and every other change you would offer. Change nothing anywhere.
