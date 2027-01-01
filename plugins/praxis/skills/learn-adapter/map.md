# The map

One file for each port and provider, `${CLAUDE_PLUGIN_DATA}/adapters/<port>/<provider>.md`, the provider in lowercase with every character outside `a-z0-9-` made a hyphen. It is this user's own and never goes in the repository. When that folder isn't known, the result is `unavailable`; write it nowhere else.

A section for each way of reaching the tool:

    ## <mcp | cli | api>
    signature: <signature>
    learned: <UTC date and time>, praxis <version>

    ### <operation, in the port's words and order>
    status: mapped | partial (not exposed: …) | unmapped
    calls:
      1. <call name> [<digest>] — <input>: <operation input | slot <key> | <from call n> | fixed value>; …
      for each <item>:
        2. …
      after all:
        3. …
      if <call n> returns none:
        4. …
      else: return <call n>
      when <input> given:
        5. …
    returns: <field>: <where in the result>; …
    failures: <tool error or condition> → <port outcome>; …
    guarantees: <guarantee> — kept (<what shows it>) | not shown (<why>); …
    unsupported: <variant> (<guarantee>) | none
    tested: read on <date> | read failed on <date> (<outcome>) | untested | untested write | write succeeded on <date>

    extras: <the names of calls nothing uses>

For artifacts, the section also says what the port reads from an adapter: which content it takes, how reach is told, and whether it has drafts, versions, sharing and retiring.

When the tool doesn't say what an error means: no way to reach it or sign in is the port's outcome for that; forbidden is its permission outcome; an unknown reference is the outcome it uses when missing and hidden look the same; a limit or a timeout is its transient one; a refusal with a reason is `refused` in vcs and `conflict` in artifacts; anything else tells the caller to change the request.

A credential is named by its key in the settings, never written out.

## Digest and signature

They show whether the tool has changed since it was learned. Compute them with a script.

- **A call's digest** is the first 12 hex characters of the SHA-256 of this, without whitespace:
  `{"name":"<call>","inputs":[{"name":"<input>","type":"<type>","enum":[…]},…],"required":[…]}`
  Inputs are sorted by name, and `enum` and `required` are sorted. `type` is the schema's own, or `""`; `enum` is `[]` when there is none. A connector's call is named without the session's prefix. A subcommand is named by its whole path, separated by spaces, its inputs are its long flags with the type `"flag"` or `"value"`, and its `required` is empty.
- **The signature** is the first 12 hex characters of the SHA-256 of all the digests, sorted and joined by NUL bytes.
