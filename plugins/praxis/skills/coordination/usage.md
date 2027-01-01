# coordination — usage

One large job, split between several workers and joined into one result.

## When to use
- A job has parts that can be built and checked at the same time, and doing them together saves real time.
- You want the opening messages for sessions you will run yourself, side by side.
- You steer a large job from a Claude Project and want its threads to do the pieces.

## Not for / use instead
- Separate tasks that happen to run at the same time → a session each with **work**; **status** shows them together.
- A job whose parts keep needing each other → **work**, in order.
- One piece for another tool, or a second reading by one → **delegate**.

## Examples
- `coordination build the importers for all six formats` — settles what they share, gives each to a background agent, and joins them on one branch.
- `coordination split this into three sessions, I'll run them` — writes the three records and the three messages to paste.
- `coordination --dry-run move every service to the new client` — shows the split and starts nothing.

## Gotchas
- Splitting uses more of your usage than one session doing the same work in order. It buys time.
- Sessions you open yourself can't be watched from here. Say when one is done, or ask for the **status**.
