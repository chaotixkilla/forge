# claude-code — delegate adapter

Implements the **delegate** capability with a subagent of the calling Claude Code session: each delegation is one subagent given the brief, working in the given worktree, and answering with the result as JSON. The [delegate](../SKILL.md) skill routes and dispatches here. Read the subagent and messaging tools' parameters from their live schemas; they may be deferred.

## Operations

1. **Run a delegation** — start a general-purpose subagent with a prompt holding the brief, the worktree's absolute path as the only place it may change files, and the result schema, asking it to end with the result as one JSON object matching the schema and nothing after it. Always run it in the background, and stop it at the port's 45-minute bound. The agent's id is the thread reference; the result is the JSON object at the end of its final report.
2. **Resume a delegation** — send the follow-up to the agent by its id, asking for a new result in the same schema.
3. **Read availability** — an interactive session has no readable usage figure for its own model: return unknown, with the time. A limit is learned when a run stops on it.

## Failure surface

- **The session can't start subagents** → unsupported.
- **The run stops on a usage limit** → unavailable, with the reset time when the limit message gives one.
- **A final report with no JSON object matching the schema** → permanent for that run, with the report's end as evidence.
- **An agent id the session doesn't know** → not-found.
