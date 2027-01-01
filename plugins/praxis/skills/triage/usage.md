# triage: usage

## When to use
- An alert is firing or users are complaining, and you need to know whether it is real and how bad.
- Several alerts are firing and you don't know which one matters.

## Use instead
- The whole response, from the alarm to the fix: **work**, which starts here.
- Getting the service back: **mitigate**.
- Finding the cause: **debug**.

## Examples
- `triage --from-telemetry=<ref>`
- `triage --from-incident=<ref>`
- `triage checkout alerts since midnight, the exports are in ops/`

## What may surprise you
- "This is noise" is a normal answer, and so is "real, but it can wait".
- The severity holds for now. It changes when the trouble grows or lasts.
- It changes nothing, not even a noisy alert.
