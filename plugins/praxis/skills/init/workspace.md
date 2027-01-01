# The workspace entry

It says where a task's work happens. What each field means is in [workspace](../workspace/SKILL.md), under "The slot".

Ask two things. **Files:** a worktree for each task (recommended), or in place. **Commands:** in the project's containers (recommended when it has a setup and the container command is installed), or on this machine. With `--degrade` the entry is switched off, since both are the user's to choose.

`env_files` are the files git ignores that the project's programs load and that exist in the main checkout. Name them, and never show what is in them.

**On this machine** (`commands: host`), that is all: `provider`, `transport` and the fields of `setup` stay empty.

**In containers**, read the setup from the main checkout with the workspace adapter's own way of describing it, and show the user what you learned as one block to confirm:

- **setup:** the definition of several services before a development environment, and that before a single build file. Its lockfiles, project name and network are the ones it really uses.
- **services:** each with its kind. An `app` or `worker` is built from this repository's code and needs `root` and `mount`; for databases, stores and caches, how a task gets a place of its own (`namespace`, with `create` and `drop` where it needs them) and how programs reach it (`reach`). A credential is always a `${VARIABLE}` from an env file, never its value. When one exists only inside a longer address, name a new variable for it, `<SERVICE>_PASSWORD`, ask the user to add it to their env file, and mark the service `missing variable <SERVICE>_PASSWORD`.
- **recipes:** the project's own commands for tests, linting, migrations and the documents it generates, as its CI runs them, without the part that starts containers. Where CI has none, take them from its scripts or documentation. Each names the services it uses.

Run none of it. Mark every new recipe, and each service that one runs in or uses, `unproven: not yet run`; the first task that uses them proves them.
