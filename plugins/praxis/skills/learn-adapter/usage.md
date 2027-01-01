# learn-adapter: usage

## When to use
- praxis has no adapter for your tool, and the tool is connected to this session or installed as a command. praxis starts this by itself the first time it needs the tool.
- You want to see, redo or delete what it learned.

## Use instead
- Saying which tool the project uses: **init**.

## Examples
- `learn-adapter --port=project-mgmt`
- `learn-adapter --port=vcs --show`
- `learn-adapter --port=knowledge --provider=<name> --dry-run`
- `learn-adapter --port=vcs --forget`

## What may surprise you
- It never tries out anything that writes. The first time praxis writes through the map, it shows you exactly what it will do and asks.
- Some operations come out as unsupported although the tool has them, because nothing shows that they are safe.
- The map is yours alone and isn't in the repository.
