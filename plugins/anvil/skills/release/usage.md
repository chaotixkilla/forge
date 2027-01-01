# release: usage

## When to use
- "Release the new version of this plugin."

## Use instead
- Only checking it: **audit**.
- Only measuring a change: **benchmark**.

## Examples
- `release --plugin=<name> --dry-run`
- `release --plugin=<name> --bump=minor`

## What may surprise you
- There is no way to force it past a failed audit or an in-development mark.
- It commits and tags here. It pushes and publishes only when you ask.
