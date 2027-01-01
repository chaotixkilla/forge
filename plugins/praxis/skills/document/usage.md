# document — usage

Write or update a document people will come back to and rely on.

## When to use
- Something works in a way others need to understand, run, undo or approve.
- A decision should still make sense to somebody who wasn't there.
- A document the project has is wrong after a change.

## Not for / use instead
- A message or a status update to someone → communicate.
- Your own record of the work → work keeps it, in the project's memory folder.
- A file that is already written and only needs publishing → artifacts.

## Examples
- `document how sign-in decides who gets access` — explains it from the code, for the people who will change it.
- `document --task=export-rate-limit` — writes what the team needs about that change, starting from its record.
- `document the release steps for the billing service` — a procedure somebody can follow and back out of.
- `document --dry-run the retry policy` — shows the document and where it would go.

## Gotchas
- It may answer that no new document is needed, and say what already covers it.
- It goes into the repository when the project keeps such documents there, otherwise to the home set in the project's configuration. Sharing it with people is a separate step you ask for.
