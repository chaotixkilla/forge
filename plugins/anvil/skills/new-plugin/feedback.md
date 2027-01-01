# The feedback switch

Every plugin can write down what went wrong in a run, for the person who maintains it. It is off unless they turn it on, by setting the environment variable `<PLUGIN>_DEVELOPER`: the plugin's name in capitals, anything but letters and digits made an underscore. Name it in the closing report and nowhere a user reads.

Lay down two files:

- **`hooks/developer-mode.py`**, run at the start of a session from `hooks/hooks.json`. With the variable set, it adds one line to the session: developer mode is on, so end each run as the feedback file says, with the full paths of that file and of the feedback folder, `feedback/` under `${CLAUDE_PLUGIN_DATA}`. Otherwise, or on any error, it adds nothing and exits 0.
- **`craft/upkeep/feedback-on-<plugin>.md`**, which says:
  - **When:** at the end of a run the user started, after its report, or when they stop it part-way. Not for a skill another skill called, or a preview.
  - **What:** only where the plugin was at fault: the user corrected it or stopped it, a part broke, a question wasn't understood, the instructions could be read two ways, or following them gave a result the user undid. Not a change of mind, and not what went well. Nothing found, nothing written.
  - **Each finding:** what went wrong, the plugin file it comes from, what in the session shows it, and how bad it was: *blocker* for a wrong result or a broken part, *friction* for a correction or a wait, *nit* otherwise.
  - **Nothing from the user's work:** no names, code, paths or quotes. The file could be handed over from any project.
  - **Where:** `<YYYY-MM-DD>-<n>.md` in the feedback folder the session was given, headed by the plugin's version and what ran, with one line to the user saying how many findings and where. If it can't be written there, show them instead. Nothing is sent anywhere.

Each skill a user can start ends with a line linking to the feedback file: in developer mode, close with feedback.
