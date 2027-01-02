# Herdr — external interactive workers

Read `~/.config/skillshare/extras/memory/herdr-workers.md` if present and the installed `hc --skill` and `herdr-app --skill` manuals. Use hc for workers; keep windows unchanged unless requested.
`hc ls --table` includes unrelated sessions. Check known task IDs with `hc get <id>` and `hc read <id>` before reuse.

### Interactive sessions and visibility

- Keep `hc run --bg` for orchestration. It detaches output from the caller; it does not select print mode or create a tab.
  For Claude Code, use the interactive launcher, never `-p` or `--print` for supervised work. Check template arguments too.
- For a requested visible launch, confirm the intended project space first. Use the installed manual's space and tab
  labels or app controls. For background launches, leave the layout alone and tell the owner the worker is hidden.
- For a missing window, match the original worker with `hc get` and `hc read`, then check `herdr-app status` and
  `herdr-app ls`. Reuse its tab if attached. If hidden, verify the destination pane and use
  `herdr-app do terminal.show --terminal <id> --pane <pane>` for a temporary view. This replaces the pane's view,
  not its process. Do not cover unrelated work; ask if the destination is ambiguous.
- Recheck the layout and terminal association before reporting where to look. Distinguish a temporary view from a new tab.
  If approval is pending, report that the view is not yet confirmed. If a one-shot process already ran, showing its
  output does not make it interactive. Preserve its results and check for active edits before proposing a replacement.

### Claude Code startup checks

- Verify the effective launcher, working directory and task against the assignment, not just the tab title. If they
  disagree, pause further instructions until you confirm the intended checkout. A different label alone is not proof.
- Check permission rules before launch. Do not combine an interior wildcard with the legacy trailing colon-star prefix
  syntax. Prefer an exact, narrowly scoped command or normal interactive approval. Never widen access to silence a warning.
- A visible cursor or startup banner is not readiness. Verify interactive mode and check for a usable prompt or
  evidence of the assigned task running. If only warnings appear, check process state and delivery before retrying.
- Distinguish an upcoming sign-in expiry from an actual authentication failure. Flag renewal to the owner if it may
  interrupt the task. Never collect credentials or change authentication on the owner's behalf.

### Dispatch once

- Reuse the assigned worker for follow-ups. For new workers check `hc templates`, then launch an interactive agent
  with `hc run --bg --name <name> --cwd <absolute-path> <template> "<first task>"`. For Codex verify `--no-daemon`.
- Include the brief path, no further delegation, and a return address. Expand the coordinator's `$HC_TERMINAL_ID`
  before dispatch. If unset, arrange to collect the report from the worker terminal yourself.
- Check `first_message.sent`. If false or delivery is uncertain, read the terminal, resolve readiness, and send only
  if the task was not received. Never launch a duplicate to fix a missing acknowledgment.

### Verify the first action for every agent

- After delivery, check `hc get <id>` and `hc read <id>` against the new brief. A prompt proves readiness only.
  Require a new task-specific result from that worker before counting it as working.
- If unclear, use `hc wait <id> --timeout 30 --json` as a bounded check-in, then inspect state and output again.
  Wait can return for a message, a timeout or a turn ending; none alone proves progress. Inspect warnings, trust
  prompts, errors and unexpected exits. If still unverified, report the gap and arrange the next check, not a second writer.

Use `hc send <id>` for follow-ups. When a result is needed, `hc wait <id>` then `hc read <id>`; idle is not proof of completion. Check child lifetime before ending the parent or handing off.
