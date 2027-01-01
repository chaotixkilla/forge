---
name: triage
description: Decide whether something wrong in production is a real incident, who it hurts and how badly, before anyone acts on it.
disable-model-invocation: true
metadata:
  flags:
    --from-incident=<ref>: start from the record of an incident, with its symptoms, times and what was already tried (a phase input, not a behavior module)
    --from-telemetry=<ref>: start from a monitoring signal, such as an alert, a metric or a trace (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

Somebody will be woken up, or left asleep, because of this answer. It is good when it rests on what users are going through, and not on what an alert says about itself. Look only: change nothing in production, and nothing in the alerts.

1. **Read the signal and what is around it**, through [telemetry](../telemetry/SKILL.md) or wherever the user points: when it began, how it has moved since, what else moved with it, and what changed in the project just before. An alert, a report and an incident's record are claims to check. An average can hide a part that is failing, and a request that succeeded can carry a failed result, so look at the parts and at what users got.
2. **Decide what it is.** With several signals, say which ones are the same trouble.
   - *An incident:* people are losing something now, or data is being damaged, and it has lasted longer than the alert's own waiting time, or a second independent sign confirms it, or it is too large to wait.
   - *A lead:* it is real, but nobody outside feels it yet. Say what to look at, and when it would start to hurt if it goes on.
   - *Noise:* it comes and goes by itself and nothing users touch moved with it. Say what is wrong with the alert.
   - *Too early to tell:* say what to watch, and when that will settle it.
3. **Say who it hurts:** what they can't do, how many of them and which, since when, and whether it is spreading, steady or fading. Take the numbers from the data and say how you counted.
4. **Set how bad it is now**, on the scale of the project's runbook when it has one, otherwise:
   - *SEV1:* most users can't do the main thing the product is for, data was lost or damaged, or somebody got at what they shouldn't.
   - *SEV2:* something important is broken, but for some users only, or with a way round it.
   - *SEV3:* a nuisance that can wait for working hours.

   What people can still do decides, more than the share of errors: a payment that goes through on the second try is a SEV2. Take the higher of two only when you can name the harm that earns it.

`--from-incident` is read through [project-mgmt](../project-mgmt/SKILL.md), [communication](../communication/SKILL.md) or [knowledge](../knowledge/SKILL.md), by where the record is kept. When nothing live can be read, judge from the report and say that is all it rests on; with no report either, stop and say what is missing.

**Give back** the decision and the severity first, then who is hurt, the signal it rests on so that anyone can look again, where the report and the live picture disagree, what was already tried, and what should happen next. Restoring the service is [mitigate](../mitigate/SKILL.md)'s job.
