# Checking that praxis can work here

Ask nothing and leave nothing behind. Give each of these *pass*, *warn* (it works, but may trip later) or *fail*, one line each, with what puts it right. `--check` runs alone, whatever else is passed.

1. **Settings:** `.claude/praxis.json` is there, can be read, and nothing in it is missing or still a menu. Without it, 2 and 3 fail too.
2. **Version:** another `praxis_version` than the installed one, or none, is a warning.
3. **Entries:** each is either complete or switched off.
4. **Identity:** git has a name and an email here.
5. **Signing:** when commits are signed, sign a temporary file outside the repository with the same program and key, in a way that fails rather than asks. When it works only because a passphrase is remembered for now, warn.
6. **Folders:** `.claude/praxis/`, the project's memory folder and the plugin's data folder can be written; test by making and removing an empty file, in the nearest folder that exists. The plugin's data folder only warns, unless the settings use a learned adapter or containers.
7. **Out of git:** the settings and `.claude/praxis/` are ignored, else warn.
8. **Reach:** praxis is switched on for the user or in the repository's `.claude/settings.json`, so that a new worktree has it too. Switched on for this folder only is a warning.

End with the worst of them as the overall result. It doesn't try any tool, token or permission; say so.
