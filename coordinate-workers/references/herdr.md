# Herdr — external interactive workers

Read `~/.config/skillshare/extras/memory/herdr-workers.md` if present and the installed `hc --skill` and `herdr-app --skill` manuals. Use hc for workers; keep windows unchanged unless requested.
`hc ls --table` includes unrelated sessions. Check known task IDs with `hc get <id>` and `hc read <id>` before reuse.

### Dispatch once

- Reuse the assigned worker for follow-ups. For new workers check `hc templates`, then launch an interactive agent
  with `hc run --bg --name <name> --cwd <absolute-path> <template> "<first task>"`. For Codex verify `--no-daemon`.
- Include the brief path, no further delegation, and a return address. Expand the coordinator's `$HC_TERMINAL_ID`
  before dispatch. If unset, arrange to collect the report from the worker terminal yourself.
- Check `first_message.sent`. If false or delivery is uncertain, read the terminal, resolve readiness, and send only
  if the task was not received. Never launch a duplicate to fix a missing acknowledgment.

Use `hc send <id>` for follow-ups. When a result is needed, `hc wait <id>` then `hc read <id>`; idle is not proof of completion. Check child lifetime before ending the parent or handing off.
