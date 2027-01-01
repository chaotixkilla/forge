---
name: spec
description: Turn a loose request into requirements that can be tested and built in order.
metadata:
  flags:
    --from-issue=<ref>: start from this tracker issue (a phase input, not a behavior module)
    --from-discussion=<ref>: start from this conversation (a phase input, not a behavior module)
    --from-scope=<ref>: keep every requirement within this approved plan, board or brief (a phase input, not a behavior module)
    --strict: don't finish while a requirement can't be checked or a question or assumption is unsettled (a phase input, not a behavior module)
    --first-pass: stop at the outline, with the gaps marked, so the user can steer (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

People will build, test and approve against this. It is good when anybody could take the finished work and say of each line whether it is met, when the person who asked would recognise what they wanted, and when nothing in it could go without somebody missing it.

1. **Find out what is wanted and why.** Work out who has the problem, what they do today and what should be different for them. Read how the thing behaves now, who else depends on that, and what the project has already decided. Put to the user the questions whose answers would change what gets built, all at once, each with the answer you recommend. When nobody answers, take the recommended one and mark it as an assumption.
2. **Replace every loose word with a rule** that needs no judgment: a number, a limit, a list, an input and its result.
3. **Write each requirement as something that will be true** of the result, not how to build it. One thing each, numbered, with an example, and one that must not happen where a reader could be in doubt. What the person who asked laid down stays as they said it; a problem with it is put to them, not corrected quietly. Name a technology only when it is imposed.
4. **Cover what the request didn't mention,** where people could expect different things or a mistake would hurt: nothing there, too much, wrong input, not allowed, something failing; each option that already exists and can be combined with the new behaviour; what stays exactly as it is, and for whom. Add speed, privacy, accessibility and legal duties where they apply. What simply goes on as today takes one line for all of it.
5. **Hold the scope.** Each requirement serves the need from step 1. What doesn't is left out, and named with the reason only when somebody would expect it.
6. **Say what comes first.** Mark what the result is useless without and what can wait. Divide the work into parts that are each useful once shipped, name the requirements in each, and put a thin one first. When it can't usefully be divided, say why.
7. **Read it back as the person testing it.** For each requirement, say how you would check it; rewrite the ones you couldn't, join the ones that say the same thing, and cut what nobody would dispute or miss. Then list apart from the requirements every rule you chose yourself that the person who asked could want otherwise, with what changes if they do, also when they left the choice to you; and what is still open, with who decides.

`--from-issue` and `--from-discussion` fetch their source through [project-mgmt](../project-mgmt/SKILL.md) and [communication](../communication/SKILL.md); what was agreed there stands, and what was only suggested is a question. `--from-scope` points each requirement to the part of the source it serves and lists what the source asks for that isn't covered; when the source can't be read, stop. `--strict` puts every assumption and open question to the user, and says the spec isn't ready while one is left. `--first-pass` gives the need, the headings and the open questions, then waits.

It says what, and leaves how to [plan](../plan/SKILL.md). Follow the form and the level of detail of the project's own specs. Put it where the request says, else publish it as [document](../document/SKILL.md) does. **Give back** what it will deliver and what comes first, where the spec is, what you checked it against, and what you assumed or need answered.
