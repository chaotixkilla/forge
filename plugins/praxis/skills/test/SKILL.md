---
name: test
description: Write and run tests that show whether a change does what it should.
metadata:
  flags:
    --changed: test only what the branch and working tree change, and what depends on it (a phase input, not a behavior module)
    --from-spec=<path>: test this spec's requirements as well, and answer for each (a phase input, not a behavior module)
    --only=<ids>: with --from-spec, test only these requirements (a phase input, not a behavior module)
    --until=<first-failure|n>: run again, unchanged, until something fails or this many times (a phase input, not a behavior module)
    --sandbox: run on throwaway data with nothing sent outside (a phase input, not a behavior module)
---
Usage & examples — when to reach for this skill, and concrete flag invocations: see [usage.md](usage.md).

These tests stay, and people will trust them. They are good when one of them would fail if the behaviour were wrong, and when nothing else makes them fail.

1. **Settle what must hold,** for what the request names, else for the branch's own commits and whatever isn't committed yet. Take it from the request, from the spec that `--from-spec` names, and from what the code promises its callers. `--changed` keeps to what those commits and the working tree change, and whoever depends on it. Where behaviour changed and nothing says it should have, that is a finding.
2. **Learn how this project tests:** the command it runs, where tests live, how they are written and at what level. Write yours the same way, and use what is already there. When it has no way to run tests, say so and stop.
3. **Choose the cases** by what is likely to break and what it would cost: ordinary use, the limits, what goes wrong, and what must be refused. Leave out a case that could only fail together with another. Check what a caller can see, not how it is done inside. Use the project's own parts for real and stand in only for what is outside it. Nothing may hang on the clock, chance, the network or the order tests run in.
4. **See each new test fail** for the reason it exists: break the behaviour it guards, watch it fail, and put the code back exactly as it was, the user's uncommitted work included.
5. **Run them with the project's whole suite, and find out what each failure is:** the code is wrong, it was already wrong before the change, the test expects something nobody promised, the setup is broken, or it fails only sometimes. One pass after a failure clears nothing. Correct a test that is wrong; never bend one to fit code that is.

`--until=first-failure` stops at ten runs; either way, report what each run gave. `--sandbox` holds for the whole run; when it can't be arranged, say so and don't run on the real thing.

**Give back** the answer first: whether the code does what it should, as far as these tests reach. Then each failure, worst first, with the input, what should have happened and what did, those from before the change apart. Then what each test file you wrote covers, and what still has no test and what that risks. With `--from-spec`, give each requirement one result: *holds*, *fails*, *unsettled*, or *not checked* with the reason. A coverage figure can show where to look; it never shows that something works.

Change no code outside the tests unless asked. A test that shows a real fault stays failing, neither skipped nor committed, until the code is put right. The others are committed on the change's branch when the change itself is already committed there and is the user's own; otherwise leave them uncommitted, and say so.
