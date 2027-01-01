# anvil

> Build Claude Code plugins and prove that they help.

[![version](https://img.shields.io/github/v/tag/chaotixkilla/forge?filter=anvil-v*&sort=semver&label=version&color=1f6feb)](https://github.com/chaotixkilla/forge/releases?q=anvil)
[![license: MIT](https://img.shields.io/badge/license-MIT-3fb950)](https://github.com/chaotixkilla/forge/blob/main/LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-6E56CF)](https://docs.claude.com/en/docs/claude-code)

**anvil is a plugin that builds plugins.** It writes a skill as one page holding what Claude can't know by
itself: your choices, your project's facts, and habits that runs have shown it gets wrong. It tries the
skill on real jobs, and can measure it against plain Claude to show whether it helps. If it doesn't,
anvil says so.

## Install

```
/plugin marketplace add chaotixkilla/forge
/plugin install anvil@forge
```

## Skills

| skill | what it does |
|---|---|
| `build` | create, change, repair or remove a skill or another part of a plugin |
| `benchmark` | run the same jobs with plain Claude, the skill and its earlier version, and compare results and cost |
| `audit` | find what would break a plugin or shouldn't ship |
| `new-plugin` | start a plugin with a few first skills |
| `release` | audit it, choose the version, write the notes, and update the catalog |

## Quick start

Ask in plain words, or call a skill directly:

```
/anvil:new-plugin for planning lessons
/anvil:build --plugin=myplugin a skill for writing letters to parents
/anvil:benchmark --plugin=myplugin --skill=parent-letter
/anvil:release --plugin=myplugin
```

`benchmark` starts real sessions and costs real money. It tells you how much at most, and asks first.

## Coming from 0.3 or earlier

| before | now |
|---|---|
| `scaffold-skill`, `codify`, `add-component`, `revise` | `build` |
| `dogfood`, `benchmark` | `benchmark` |
| `audit-contract`, `audit-tool-leaks`, `audit-packaging`, `audit-context` | `audit` |

Plugins built with an earlier version keep working and need no changes.

## Developing anvil, or a plugin you build with it

An installed plugin runs from its install copy, so a skill or agent you've just edited in your working
tree doesn't take effect until you reinstall. To run the working tree's copy instead, start the
session with it:

```
claude --plugin-dir path/to/plugins/anvil
```

The working tree's skills and agents then replace the installed ones for that session. Pass
`--plugin-dir` once per plugin you're changing.

Each plugin records the anvil standard it was built under, in `.claude-plugin/anvil.json`.
`audit` reports a plugin whose recorded standard is older than the current one, and names
the conversion that brings it forward.

## License

[MIT](https://github.com/chaotixkilla/forge/blob/main/LICENSE) © Sérgio Salgado
