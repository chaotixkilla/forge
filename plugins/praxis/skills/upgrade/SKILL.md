---
name: upgrade
description: Move a dependency to a new version: read the span's changelogs and migration guides, capture the current green state, grade the upgrade's reach, bump it to the project's posture, fix what breaks at its cause, and prove the checks green again. Returns the committed upgrade; delivering it is the caller's.
disable-model-invocation: true
metadata:
  flags:
    --scope=<pattern>: work only within the paths matching the glob, and report what is needed outside it (a phase input, not a behavior module)
    --module=<name>: work only within the named subsystem, and return its owners with the change (a phase input, not a behavior module)
    --changed: work only within what the current changes already touch (a phase input, not a behavior module)
    --checkpoint-commit: commit at each step that leaves the checks green (a phase input, not a behavior module)
    --require-clean: refuse to start when the working tree has uncommitted changes (a phase input, not a behavior module)
    --changelog: add an entry for the upgrade to the project's changelog, written for its users (a phase input, not a behavior module)
    --dry-run: report the upgrade and its risk without changing anything (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

What a new version changes is known by its publisher, not by memory, and what it breaks shows only against how things stood before.

1. **Know the move:** the version in use, from the lockfile, and the target. With no dependency named, list what is behind and ask which. Without a named version, take the newest release in the current major that has been out for a week, or sooner when it fixes a vulnerability, and mention any newer major; before 1.0, a minor version counts as a major. A version the user named is taken whatever its age, unless the project's own policy refuses it; say so when it is under a week old. With `--require-clean`, stop first if anything is uncommitted, untracked files included, and name it, moving nothing aside; praxis's own files and other worktrees don't count, and a tree whose state can't be read isn't clean.
2. **Read what the publisher says** about every version in between: release notes, changelog, migration guide. Keep what touches how this project uses the dependency. Say which versions had nothing to read.
3. **Run the project's checks before changing anything.** Where none cover the code that uses the dependency, note what it does now, for comparison. Checks that already fail, or can't run here, are part of the picture: say so and carry on.
4. **Size it.** Find what uses the dependency, what else shares the same copy, and any stored data or public interface it reaches. A stored format or public interface that changes needs its migration in the same work. When that can't be built, or something released separately would break, stop and say what is missing and who has to agree. `--scope`, `--module` and `--changed` bound what you may edit, to those paths, that subsystem or what is already being changed; report what is needed outside, and with `--module` its owners. `--dry-run` ends here.
5. **Move it the way the project does,** pinned or ranged as the rest are, with the lockfile. Where nothing shows the way, an application pins and a published library gives a range. Take major versions one at a time, with the checks green before the next.
6. **Fix what breaks where it breaks,** by the migration guide, not with something that hides it. Each fix gets a test that fails without it.
7. **Check again.** What passed before passes now, and every change in behaviour is one the publisher announced and the project means to take.
8. **Commit** only what the upgrade changed, saying why, on a branch of its own when the current one is the project's main one. `--changelog` adds an entry for the project's users in its existing format; where there is no changelog, propose the entry instead. When step 7 doesn't hold, or what it needs couldn't run, leave the change uncommitted and say what is missing; steps already committed under `--checkpoint-commit` stay. Push nothing.

The result is whether the upgrade is in, or where it stopped and what would unblock it. Give it with the versions moved, what changed for the project and where the publisher says so, how risky it is and what it reaches, the checks that ran, how to undo it, and what is left to do.
