---
name: release
description: Release a plugin's new version to its marketplace: audit it, choose the version, write the notes, update the catalog, commit and tag. Stops on an unfinished plugin or a failed audit.
metadata:
  flags:
    --plugin=<name>: the plugin to release; asked for when it isn't clear
    --bump=<major|minor|patch>: the size of the step; worked out from the changes when not given
    --dry-run: show the version, notes and catalog change, and write nothing
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

1. **Check it may ship.** Stop if [audit](../audit/SKILL.md) finds something that would harm or break it for a user. Nothing overrides that: the plugin gets fixed first. If its README still says it is in development, ask whether it is finished; only on a yes, remove that line and go on.
2. **Choose the version** from what someone who has the last version would notice. Skills, flags, defaults, settings and the form of results all count, and so does wording that changes behaviour. A first release keeps the version it has.
   - From 1.0.0: something that worked now fails or acts differently is *major*; something new is *minor*; the rest is *patch*.
   - Below 1.0.0: a break is *minor*, everything else *patch*. Going to 1.0.0 is the user's decision.
   - In doubt, take the larger. Say so when `--bump` contradicts the changes.
3. **Bring older installs along.** When the release changes a format, a setting or where something is kept, it carries what moves an older one forward, or the notes say exactly what to do by hand. Try it on something the old version made; with `--dry-run`, only say what it would need.
4. **Say what is measured.** When a skill's behaviour changed and nobody ran it against the last version, tell the user and offer [benchmark](../benchmark/SKILL.md) before going on.
5. **Write it**: the version in the manifest, the same version, name and folder in the catalog, and the notes, in the project's changelog or in the tag's message when it has none. The notes let somebody decide whether to upgrade without reading the changes: what breaks and what to do about it, what is new, what is fixed, in terms of what they can do. `--dry-run` shows all this and stops.
6. **Commit and tag** those changes alone, in the project's own style, the message naming the plugin and version. Push, publish or announce only when the user asked for this release to go out.
7. **Report** the version and why, the notes, and what is still to be done to reach users.
