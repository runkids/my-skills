# Add Reference

Record external observations into `.feature-radar/references/`.

## Before You Start

Keep this quick. Read only Project Context in `base.md`, the file names in `.feature-radar/references/`, and any file there on the same subject. Skip `references/DEEP-READ.md`; planning runs do the full check.

## Behavioral Directives

<HARD-GATE>
Read and follow `references/DIRECTIVES.md`.
</HARD-GATE>

## Workflow

1. **Identify the source** — use what the user shared; ask only if it is unclear which of these it is:
   - Interesting project, technique, or creative approach?
   - Ecosystem trend or emerging pattern?
   - Notable feature or solution from a related project?
   - User comparison, feedback, or question?
   - Research, article, or talk with relevant insights?
2. **Gather context** — URL, date, key details. If the user provides a GitHub URL, fetch the issue/PR for full context.
3. **Classify** — determine the right file:
   - Existing reference file → append a new entry
   - New topic → create `.feature-radar/references/{topic}.md`
4. **Write the entry** — include what it means for this project under Implications.
5. **Update base.md** — if you created a file, set the references count in Tracking Summary to the actual number of files
6. **Report** — say what was saved and where. Mention a new opportunity, a change to an existing one, or an ecosystem trend only if the entry clearly suggests one. Do not wait for confirmation; the user can correct the entry afterwards.

## File Format

Use the format defined in `references/SPEC.md` § 3.5 (`references/{topic}.md`).

## Naming Convention

Name by the subject being tracked, not the event:

- Good: `vercel-skills-ecosystem.md`, `agent-path-conventions.md`, `cli-ux-patterns.md`
- Bad: `2026-02-18-update.md`, `interesting-finding.md`

## Guidelines

- Always cite source URLs and dates for traceability.
- Append new entries chronologically to existing files — don't create a new file per observation.
- Be objective. Record what happened, then assess implications separately.
- If the observation reveals an unmet need or innovation opportunity, proactively suggest creating an opportunity.

## Example Output

```
→ Appended to references/cli-ux-patterns.md
→ Suggested: new opportunity "interactive config wizard"
→ Updated base.md: references 3 → 3 (appended, not new file)
```

## Completion Summary

Do not use the full template. Reply in one to three lines: the file, what was added, and a suggested opportunity if there is one.
