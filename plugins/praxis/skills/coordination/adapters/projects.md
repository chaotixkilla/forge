# projects — coordination adapter

Claude Projects (claude.ai, public beta): the project's main conversation is where the user steers the job, from a phone too, and each piece is a thread. The [coordination](../SKILL.md) skill's steps hold; this page says what is particular to a Project. Find the tools for threads and project memory among the session's own, and read their parameters from their live schemas.

**Applies when** this session's own tools can start a project thread. A session started in a terminal or an editor belongs to no project: it reaches the same work through the task records.

- **Threads run on the user's machine** while `claude remote-control` runs in the repository, started so that each session gets its own worktree (flags: `claude remote-control --help`). Its status line shows how many it can run at once, which the main conversation can't read, so ask the user before starting the first thread. The first one waits until the user allows work in the folder. When it isn't running, say so and start nothing; a thread in the cloud has neither the task records nor the project's praxis settings.
- **Threads need praxis** where their worktrees are: enabled for every checkout of the repository, not for one path.
- **The records are on the machine, and the main conversation can't read its files.** A thread starts with the project's instructions, not its memory, so its first message says where its record is. Have every thread write its record and post the same to the project conversation: when it settles something another piece relies on, when it needs an answer, and when it stops. The main conversation keeps the plan and the decisions in project memory from those posts; where the two differ, the record on the machine is right.
- **Questions stay in their thread.** A thread doesn't take the user's approval from another conversation. Tell the user which thread is waiting and for what.
- **A thread the user has to reply to, to go on,** such as one sent back with a failure, gets its message written for the user to paste.
