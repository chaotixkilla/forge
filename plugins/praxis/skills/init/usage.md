# init: usage

## When to use
- praxis is new in this project.
- A tool, a channel or a person changed, or praxis was updated.
- You want to know whether praxis can work here (`--check`).

## Use instead
- Claude Code's own settings, permissions and hooks: its settings, not this.
- Letting praxis work out a tool it doesn't know: it does that by itself, or **learn-adapter**.

## Examples
- `init`
- `init --phase=team`
- `init --phase=project_mgmt`
- `init --dry-run`
- `init --degrade`: in a run with nobody to answer
- `init --check`

## What may surprise you
- Nothing is connected or tried. A wrong entry shows at its first use.
- The file is yours and stays out of git.
- It never asks for a token. When one is needed, you enter it in praxis's settings in Claude Code.
- Run again, it changes only what is new and what you ask for.
