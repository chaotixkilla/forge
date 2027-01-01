---
name: communicate
description: Write a message about the work for a named audience.
metadata:
  flags:
    --audience=<peer|newcomer|exec|external>: who it is for, when the request doesn't say or says otherwise (a phase input, not a behavior module)
    --as=<doc|message|walkthrough>: the form it takes (a phase input, not a behavior module)
    --lang=<code>: write it in this language (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

Somebody will read this between other things. It is good when the first lines tell them what it means for them and what, if anything, they have to do, and when nothing in it turns out to be untrue.

1. **Settle who reads it and what they will do with it.** `--audience` decides when given: a *peer* knows the system, a *newcomer* knows the field but not this project, an *exec* decides and wants the effect, not the mechanism, and an *external* reader knows nothing of what goes on inside. With several readers, write for the one who knows least, or put what everyone needs first and the detail after. When you can't tell who it is for, ask.
2. **Get the facts from where they are:** the change, the record, the decision, the numbers, read now and not remembered. Think through what the reader will do next and what they need for it: what must be true first, what happens to them and when, what can go wrong, what stays the same. What they need and you can't find is said to be missing, or asked of the user, never filled in.
3. **Choose the form.** A message, for what matters now. A document, for what people will come back to: that is [document](../document/SKILL.md)'s job. A conversation, for what people still disagree on: write what to go through and what it has to settle, which is what `--as=walkthrough` asks for. `--as` decides when given.
4. **Write it** with the point first, then what they have to do and by when, or that nothing is needed. Use their words, and explain or leave out the rest. Say plainly what doesn't work, what isn't certain and what it costs them. For a decision, say why, and what was turned down. Sound like the project's earlier messages to the same people, where there are any.
5. **Read it as they would.** Could they act on it without asking you anything? Is every statement so? Does anything name what they shouldn't see or can't open: a person at fault, something internal, a secret, how this text was made? Then cut what they wouldn't miss.

An account of something that went wrong is written here, whatever its length. It gives the times, everything that contributed, how it was noticed and put right, and what will be done about it, each with its owner or none yet, and which of them would stop it happening again. It says what allowed the mistake, not who made it.

`--lang` writes it as somebody who works in that language would; names in the code stay as they are. Point out any passage whose translation you aren't sure of.

**Give back** the text, ready to send, and nothing of yours inside it. Apart from it, in a line or two: who it is written for, where it should go, and what you assumed or couldn't confirm. Send it only when the request says to send or post it, through [communication](../communication/SKILL.md).
