---
name: plan
description: Turn requirements into a design that can be built, fitted to the existing system.
metadata:
  flags:
    --from-spec=<path>: design against this written spec and answer to each of its requirements (a phase input, not a behavior module)
    --prior-art=<ref>: start from this existing design or system, saying what is kept and what differs (a phase input, not a behavior module)
    --deep: look wider before choosing and have the design challenged before giving it back (a phase input, not a behavior module)
    --critics=<n>: how many independent readers challenge the design; none when absent, two under --deep (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

Somebody will build from this, and somebody may have to approve it first. It is good when two people could each build from it without asking anything and end up with the same thing in every way that matters to somebody else, and when nothing in it could go without them missing it.

1. **See what the change will meet.** Read the requirements, then the code it lands in and one step further: what calls it, what it relies on, what data already exists, and why it is the way it is. Find how the project already does something similar. Name real places, not likely ones. When the requirements leave open what is wanted, not only how, ask the user first, as step 1 of [spec](../spec/SKILL.md) does, without writing a spec.
2. **Choose the approach.** Compare the ways that would really work, the smallest change and what the project already has among them. Say which one, what decided it, why each other lost, and what would reopen the choice. When there is only one sensible way, say that instead of inventing rivals. When keeping a requirement or a limit costs more than it seems worth, design for it as it stands and raise the question. When no way can keep it, stop there and give back what stands in the way.
3. **Fix what others will rely on, exactly:** names, types, defaults, what comes back, what is refused, what is stored. Leave the builder whatever nobody else would notice. For every existing piece the design changes, go through everything that uses it and say what each will see.
4. **Work through what is easy to get wrong.** Take the new behaviour through the existing one step by step, together with each option and state it can meet, and write down the result expected. Where several things must all happen, say what is left when it stops halfway, runs twice, or runs beside another.
5. **Plan how it reaches people:** the order of the steps, what happens to existing data, what keeps working meanwhile, how to go back and until when, what to watch. Measure beforehand whatever the change will make impossible to compare later. A step that can't be undone names who agrees to it first. When it is simply merged, one line says so.
6. **Cut it into pieces** that can each be built and checked alone, in order, each with what shows it is done. The first goes thinly through the whole path.
7. **Test the design before giving it back.** Name the belief it depends on most, and check that one now with the smallest thing that settles it; when that isn't possible, checking it is the first piece. Go through the requirements one by one and point to what meets each. Every decision is made, with its reason, or listed with who has to make it. Then cut whatever is said twice or anybody would do anyway.

`--from-spec` takes that spec as settled: a problem you find in it is reported, not designed around. `--prior-art` reads that reference before step 2 and gives the reason for each difference. `--deep` compares at least one more way than you would have, from outside the project too. `--critics` comes after step 7: give the requirements and the design, without your doubts, to that many fresh readers, in this order: the [adversary](../../agents/critics/adversary.md), the [assumption hunter](../../agents/critics/assumption-hunter.md), then more adversaries. Check what they say against the code and change the design where they are right.

Write no code beyond what fixes a contract. Put the design where the request says, else publish it as [document](../document/SKILL.md) does. **Give back** the approach in a few lines, where the design is, what you checked and how, and what is still to be decided.
