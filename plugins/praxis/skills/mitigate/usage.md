# mitigate: usage

## When to use
- Something live is broken, people are hurting, and you want it stopped before anyone works out why.

## Use instead
- Deciding whether it is a real incident: **triage**.
- The whole response, with the cause and the fix: **work**.
- Only the cause: **debug**.
- Releasing a change: **roll-out**.

## Examples
- `mitigate checkout has been failing since the 14:00 release`
- `mitigate --watch`

## What may surprise you
- It acts on the live service when the step can be undone, and asks first when it can't.
- It never changes code, even when the fix looks obvious.
- Some steps come back as an instruction for whoever owns them.
