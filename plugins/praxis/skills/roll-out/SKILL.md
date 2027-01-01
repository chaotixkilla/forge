---
name: roll-out
description: Take a merged change out to an environment — confirm that environment deploys from the branch it merged into, release at a pace that fits what a mistake would cost, confirm it arrived, and judge from live signals whether it is healthy.
disable-model-invocation: true
metadata:
  flags:
    --target=<env>: the environment to release to (a phase input, not a behavior module)
    --watch: stay until the release and its signals settle, instead of reporting how they look now (a phase input, not a behavior module)
    --dry-run: report the environment, the pace and the release that would run, and change nothing (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

A release reaches people. Know how to take it back before it goes out.

1. **Know the environment.** Release only to one the user named, with `--target` or in the request; there is no default, so ask when none is. Confirm from the project's deploy configuration that it deploys from the branch the change merged into. If it doesn't, or that can't be told, release nothing and say so.
2. **Size the pace to the cost of being wrong.** What a redeploy puts back can go out at once. What would hurt many people goes out in stages. What can't be undone, such as removed data or a changed public contract, goes behind a switch that turns off without a redeploy, or in steps that each can be reversed; without one of those, stop and ask. When production is already broken, speed counts for more, but the way back still has to exist.
3. **Release** through [ci](../ci/SKILL.md), respecting any approval or delay the environment enforces. Accepted is not arrived: confirm the new version is running before saying so.
4. **Judge its health** through [telemetry](../telemetry/SKILL.md): errors, latency, traffic and load for the part that changed, against how they looked before. Say which it is: healthy, with what was watched and for how long; unhealthy; too early to tell; or not checked, and why. A few quiet minutes are not proof. `--watch` stays until the release and its signals settle; without it, report how they look now.

`--dry-run` stops before step 3 and says what would be released, where and at what pace.

If the release fails or looks unhealthy, stop there and recommend going back or going on, with the evidence. Reverse it without asking only when the user has already said to.

The result is what is running where, how much of it is exposed, its health, how to take it back, and what remains, such as the next stage or removing a switch.
