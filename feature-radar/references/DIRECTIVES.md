# Shared Behavioral Directives

Follow these directives throughout every route:

1. **Ground claims in the code** — Base classifications and feature descriptions on what the implementation does, not on file names or README claims.
2. **Artifacts over conversation** — Write findings to files, not just chat messages. Every substantive output must persist in `.feature-radar/`.
3. **Do not stop mid-flow** — Continue through all workflow steps; the only pauses are the explicit checkpoints, and none when nobody can answer (see below). If a step yields no results, state "No findings" and continue to the next step.
4. **Refresh the ranking** — After adding, changing, or removing a file in `opportunities/`, run `bash "{skill-dir}/scripts/ranking.sh"` from the project root. It rewrites the Ranking table in `base.md`. `{skill-dir}` is the directory that contains the feature-radar SKILL.md.
5. **Validate what you wrote** — After changing files in `.feature-radar/`, run the script per `references/VALIDATE.md` and fix errors in the files you changed before presenting the summary.

## When Nobody Can Answer

Use these rules only when it is clear that nobody will reply during the run: a scheduled or non-interactive run (such as `claude -p`), or the user said not to wait. If unsure, ask as usual. They replace every instruction to ask, wait for approval, or stop at a checkpoint.

**Continue with work that only adds information**: `base.md` on a first run, new opportunities, specs, and references, evaluations, counts, and the ranking.

**Do not decide for the user.** What the user asked for in the request itself, such as "#3 is done", is already answered. Otherwise, never do any of these:
- Create, move, or delete a file in `archive/`, or delete a file in `opportunities/`
- Change `**Status**`, reopen a Deferred item, or remove an `**Implemented**` line
- Edit anything outside `.feature-radar/`, such as `.gitignore` or `AGENTS.md`

Write each of those as a proposal under `## Waiting for You` in `base.md` (SPEC.md §3.1), since nobody may read the conversation. On a first run, include "Does base.md describe the project accurately?". Do not repeat a question that is already there. If a catch-up proposal is waiting, leave `**Last Reconciled**` unchanged.

End with the completion summary and list what is waiting for the user.

**Next time the user is present**, on any route except validate, show the waiting items first and ask about them together. Apply what they confirm, then remove the answered entries. For the reference and learn routes, save the note before asking.

## Completion Summary Template

When all steps are done, present:

```
── Feature Radar: {Workflow} Complete ──

Files created:  + {path} (new)
Files updated:  ~ {path} (what changed)
Files removed:  - {path} (why)
Counts: archive {n}, opportunities {n}, specs {n}, references {n}

Suggested next:
- {what to say} — {reason based on this session's output}
- {what to say} — {reason}
```

Pick 2-3 suggestions from this menu based on what happened in this session:

| Condition | Suggest saying |
|-----------|---------|
| New opportunities were created | `feature-radar evaluate` — prioritize the new opportunities |
| A high-priority opportunity was identified | `feature-radar #N` — deep-dive on {opportunity name} |
| Features were archived | `feature-radar what did we learn from {feature}` — extract learnings from the archived work |
| External observations were recorded | `feature-radar find more about {reference topic}` — expand on the reference |
| Open items have no `**Evaluated**` date, or one more than 2 weeks old | `feature-radar evaluate` — rank them on current evidence |
| The newest `**Created**` date is more than 2 weeks old | `feature-radar find new ideas` — refresh with a new scan |
| Top recommendation was proposed | `enter plan mode` — start implementing the top pick |

Do not end with "this should work" or "try this". End with the summary above.
