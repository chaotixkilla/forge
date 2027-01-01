---
name: verify
description: Prove a change works by driving the real running app the way a user would.
metadata:
  flags:
    --from-spec=<path>: check this spec's requirements and answer for each (a phase input, not a behavior module)
    --only=<ids>: with --from-spec, check only these requirements (a phase input, not a behavior module)
    --flows=<list>: check exactly these flows, named as the project names them (a phase input, not a behavior module)
    --ux: also report what is confusing or tiring for somebody using it for the first time (a phase input, not a behavior module)
    --as-user=<persona>[,<persona>...]: also go through it as each of these users would, assistive technology included (a phase input, not a behavior module)
    --sandbox: run it on throwaway data with nothing sent outside (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

Somebody will rely on the change because of this answer. It is good when everything it says works was seen working, in the real thing, reached the way its users reach it. Passing tests and code that looks right are not that.

1. **Settle what should be seen to happen.** The change is what the request names, else the branch's own commits and whatever isn't committed yet. Take the list from the request, those commits, and what the change tells its users in help and documentation. Write down each thing a user should now be able to do, in every form it is offered, what must be refused or stay as it was, and what the user should see. With `--from-spec` the list is the spec's requirements; with `--flows` it is exactly those flows.
2. **Run the real thing** the way the project starts it, and make sure it is this code that is running. Note the version, the settings and whatever stands in for something real. When it can't be started without changing the project's code, that is the finding. Where a step would send, charge or alter something real, use a throwaway copy, or stop before that step.
3. **Use it as its users do.** Come in where they come in and look where they would look: a success message is not the result, so go and see the result itself. Use the kind of data real use brings, more than one of everything, not only the simplest example. Calling the code directly or through its tests doesn't count. Write down what you did and what happened as you go.
4. **When something goes wrong, find out what you are looking at.** Do it again from the same start. Try it without the change, to see whether it was already so. When the setup is to blame, repair it, say so, and do the step again. It is still a defect when the change needs something it never says it needs, or fails without telling the user.
5. **Give each thing on the list one result:** *holds*, every step seen to work; *fails*, seen going wrong again when repeated; *unsettled*, tried but not established either way; *not checked*, with what stood in the way. A step you didn't see is never counted as working.

`--ux` goes through it once more as a newcomer and reports where they would stop, guess or go wrong, with what they saw there. `--as-user` goes through it with what each named user can see, knows and has to hand, and reports each one apart. Neither changes the results above. `--sandbox` holds for the whole run, not only the risky steps: throwaway data and nothing going out; when that can't be arranged, say so and don't run it on the real thing.

Fix nothing. **Give back** the answer first: whether it works, for what was checked and where. Then each failure, worst first: the exact steps and data to see it again, what should have happened, what did, and whether the change caused it. Then what is unsettled or not checked, and why, and what holds. A failure whose cause isn't known goes to [debug](../debug/SKILL.md).
