# Pi Roam — other sessions

Inspect `api("pi__agent_to_agent__messages")`. These are peers, not child workers.

- Use `list({})` and pagination to resolve a known intended session and check start/reply rights. Reachability alone does not authorize sharing. Confirm project and artifact access; do not assume a shared filesystem.
- `send({session, message})` is one-way. Ask the peer to explicitly send back the task ID, revision, evidence and blockers to the originating session. Its normal final answer is not delivered automatically. A reply-only channel may allow just one response; prioritize the result over an acknowledgment.
- Messages normally queue. Use `steer: true` only for an agreed mid-run change. Never stop unrelated runs or change inbox permissions.
- For recovery, `answer({session, entries})` can show recent final answers, not necessarily yours. Match sender, task and revision before accepting. On refusal, report the block.
