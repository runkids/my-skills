# Pi Roam — same-session helpers

Inspect `api("pi__subagents__tools")` for current signatures. Operations below use that namespace.

- On resume, `list({})` identifies this session’s helpers. Names are session-local; a new session cannot adopt them by name. Ask the original session for a handoff if needed.
- `spawn({name, task})` starts a fresh helper with the brief. Default folder is shared, not isolated. Set `location` for an existing separate folder. Use a tool allowlist when appropriate.
- Keep helpers reusable for revisions via `send({to: name, message})`. Use `wait: true` on spawn/send for an inline result; check errors. `once: true` waits and archives, so reserve it for disposable tasks.
- Without wait, finish dispatch and end the turn; reports arrive automatically. Do not poll list/answer. Use `answer({name})` to recover a prior result on resume.
- Stop only your assigned helpers when necessary; inspect partial writes before reassigning.
