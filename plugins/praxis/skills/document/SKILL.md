---
name: document
description: Write or update a document people will come back to.
metadata:
  flags:
    --task=<name>: document the named task, starting from its record (a phase input, not a behavior module)
    --dry-run: show the document and where it would go, and publish nothing (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

Somebody will open this without having been there, because they have something to decide or do. It is good when they can, and when nothing in it could go without them missing it.

1. **Know who opens it, and why.** Take the readers from the request, else from who will use, run, change or approve the thing. Write down the questions each will bring, then walk through what each will do with the answers, step by step: what a step needs, when it won't work, and what they see and do then. Those are what the document covers. When there are readers with different needs, say early which part is for whom.
2. **See what exists.** Look where the project keeps its documents. When one covers this already, update it where it is and in its own form: correct what is wrong or missing and leave the rest. When the code or an existing document answers the questions as they stand, point there and write nothing new. `--task` starts from that task's record, under `tasks/` in the memory folder the host keeps for this project, outside the repository.
3. **Take every statement from its source:** the code, a run, a record, the person who decided. Run a command before you tell someone to run it, when that is safe here. Where sources disagree or nothing settles a point, say so and say who would know. An inference is marked as one.
4. **Give each document one job.** Explaining, instructing, recording a decision and listing facts to look up go in separate documents that link to each other, or in clearly separate parts when they are short.
5. **Write it to be read quickly.** Open with the answer or what the reader must do. Explain the project's own terms, codes and names the first time. Draw what is easier seen than read: how parts connect, what happens in order, what differs before and after. Say how things are now; history stays out unless it is the subject.
   - *How something works:* what it does, the path through it, the cases that surprise people, where to change it.
   - *How to do something:* what is needed first, the steps in order with what the reader sees when each worked, and how to back out.
   - *A decision:* what was chosen, what against, why, what it costs, and what would reopen it.
   - *A change:* what is different and for whom, what they must do and in which order, how to undo it in code and in data, what to watch and what a bad sign looks like, what was left out.
   - *A problem:* what people see, how to see it again, what is known and how it is known, how far it reaches. Causes and fixes stay apart from the facts.
6. **Read it back as each reader,** with only the document in front of you. Answer the questions from step 1 from it, check each step and fact somebody will act on against its source, and look at each picture as it will appear. Fix what fails, and cut what answered nothing.
7. **Publish** it. An updated document stays where it is, replacing its earlier version. A new one goes into the repository when the project keeps this kind there, otherwise through [artifacts](../artifacts/SKILL.md) to the home the project has set, which needs no asking. Anywhere else, and giving people access, only when asked. When no home is set or publishing fails, don't stop to set one up: save it as a file in that memory folder and say so. Hand it over as one titled page, with subpages only when readers would open them separately. Documents of one set share their order, headings and way of drawing.

`--dry-run` stops before step 7 and says where the document would go.

Keep out secrets, personal data the reader doesn't need, and how the document was made. **Give back** where it is, who can open it now, and what it leaves open.
