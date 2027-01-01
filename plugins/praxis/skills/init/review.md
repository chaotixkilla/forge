# When praxis was here before

## Settings that exist

Start by showing, a row for each entry: *stays*, *can be updated* and what would change, or *new* in this version. Give the version that wrote the file (`praxis_version`) and the installed one. Then settle only what is new, the updates the user accepts, and what they ask to change. Everything else stays exactly as it is, the team and `output` included.

- Older forms still work, so an update is an offer: a single `knowledge` provider becomes one source, with its root; an `artifacts` map of `destinations` becomes one `destination`, from its `default`, and you name the others that are dropped; documents kept inside the repository outside `.claude/praxis/` can move to `.claude/praxis/docs/`, copied there, with the old ones left for the user to remove.
- Keep any key you don't know, where it is, and list it in the report as unread by this praxis. Keep a `developer` key without mentioning it. Keep every service and recipe that a run has proven, which are those with no `unproven` mark.
- An `output` value that isn't one of those allowed is reported with the ones that are, and left.
- When the main checkout has no file but the session's project folder has, that one is the existing file: write the result to the main checkout, and say that the old file can go.

## Lines about praxis in the project's instructions and memory

Read the files that every session here loads (`CLAUDE.md`, its local variant, those in subfolders) and the memory Claude keeps for this project. Find only the lines that:

- name a praxis skill or flag that this version doesn't have (`${CLAUDE_PLUGIN_ROOT}/skills/`), or an "act";
- tell sessions to work against how praxis works: taking engineering work through `work`, committing it on its own branch, keeping a record of each task in the memory folder. A convention of the project's own, such as its test command or commit style, is not one of these;
- explain by hand what an entry in these settings now does;
- stand between `<!-- praxis:begin -->` and `<!-- praxis:end -->`, which an older setup wrote.

Show them with file and line, and offer to remove them, all or some. For one that explains something by hand, also offer to move what it says into the entry it belongs to. Remove only what the user accepts, and nothing else in the line's file; a memory note goes together with its line in the index. When an edit is refused, give them the lines to remove themselves.
