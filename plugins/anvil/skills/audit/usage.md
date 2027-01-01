# audit: usage

## When to use
- Before releasing a plugin. **release** runs it for you.
- A skill's file seems to be ignored, or something ships that shouldn't.

## Use instead
- Whether a skill is any good: **benchmark**.
- Changing how a skill behaves: **build**.

## Examples
- `audit --plugin=<name>`
- `audit --plugin=<name> --fix`
- `audit`: every published plugin, and the catalog

## What may surprise you
- It changes nothing unless you pass `--fix`.
- A clean audit says the files are sound. It doesn't say the skills help.
