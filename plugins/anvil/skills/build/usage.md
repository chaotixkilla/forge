# build: usage

## When to use
- "Make a skill that writes our release announcements the way we do."
- "The review skill keeps reporting style nits. Fix that."
- "Here are six complaints about the plugin." (`--from=<file>`)
- "Add support for our tracker."

## Use instead
- A whole new plugin: **new-plugin**.
- Only measuring, with nothing to change: **benchmark**.
- Only checking a plugin's files: **audit**.

## Examples
- `build --plugin=<name> a skill for weekly status notes`
- `build --plugin=<name> --from=feedback.md`
- `build --plugin=<name> --measure a skill for reading query plans`
- `build --plugin=<name> --dry-run split the import skill`

## What may surprise you
- It may tell you that you don't need the skill.
- It tries the result itself, but compares it with plain Claude only when you agree or pass `--measure`: those are real sessions and cost a few dollars.
