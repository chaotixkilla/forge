---
name: mitigate
description: Get a broken live service working again before its cause is known, in a way that can be undone, and check that it stays well.
disable-model-invocation: true
metadata:
  flags:
    --watch: stay until the service has been well for long enough, instead of reporting how it looks now (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

People are being hurt now, so stopping that comes before explaining it. It is good when the service works again, nothing was made worse on the way, and whoever looks for the cause can still find it.

1. **Know what has been tried.** Read what was done already and what it changed, so as not to repeat it or undo it blindly.
2. **Choose the quickest action that can be undone:** going back to the last good version, switching a feature off, moving to a healthy copy, turning some traffic away. Before you settle on one, look at what it would break by itself. An older version may not be able to read data written or reshaped since; a restart loses whatever was only in memory. Something that can't be undone needs the user's yes, with what would be lost spelled out; with nobody to ask, recommend it and don't do it.
3. **Save what the action would erase** and nothing else keeps, such as the state of a process or work it hasn't finished. What takes seconds is always worth it; what would make the outage longer needs a reason. When somebody may have broken in, evidence weighs more: cut the machine off instead of wiping it.
4. **Do it**, the way the project does such things: a return to an earlier version through [ci](../ci/SKILL.md), anything else by the runbook when the user has asked you to act. What belongs to somebody else, or what you have no way to do, is given back as the exact step to take and who takes it. Never change code here. Write down each action and its time, so that its effects aren't taken for the fault's.
5. **See that it worked** in the signal that showed the harm, through [telemetry](../telemetry/SKILL.md) or wherever the user points. An accepted command or a cleared alert is not that. It works when users get what they should, as they did before the trouble, and it goes on for as long as the alert itself waits, or through a busy period when the trouble comes with load. Say which it is: well again, with what you watched and for how long; not well; too early to tell; or not checked, and why. `--watch` stays until it is one of the first two; without it, report how it looks now. If it didn't help, undo it before trying the next, unless that would hurt more.

**Give back** how the service is, first. Then what was done and when, how to undo it, and what you saved and where. Say whether it is a *lasting* answer, since the fault can't return while things run normally, or a *stopgap*, since it can, and what it leaves people without. Then what is still owed: the cause, the real fix, anything already damaged that needs putting right, and who does each, or that nobody has it yet. A service that works again is not an incident that is over.
