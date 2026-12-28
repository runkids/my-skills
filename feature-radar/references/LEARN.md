# Extract Learnings

Capture reusable knowledge from completed work into `.feature-radar/specs/`.

## Before You Start

Keep this quick. Read only Project Context in `base.md`, the file names in `.feature-radar/specs/`, and any file there on the same subject. Skip `references/DEEP-READ.md`; planning runs do the full check.

## Behavioral Directives

<HARD-GATE>
Read and follow `references/DIRECTIVES.md`.
</HARD-GATE>

## Workflow

1. **Identify the source** — use what the user described; ask what was just completed (feature, bug fix, refactor, investigation) only if it is unclear
2. **Analyze the work** — if the user stated the lesson, use it. If they asked what was learned, review the related commits, changed files, and implementation decisions
3. **Extract knowledge** — classify each reusable piece into exactly one category, and state the classification in your output:
   - **Pattern**: recurring solution worth replicating (e.g., "three-tier config merge")
   - **Decision**: architectural choice with rationale (e.g., "YAML over JSON because...")
   - **Pitfall**: mistake or dead end to avoid
   - **Technique**: implementation approach that worked well

4. **Write to specs** — create or append to `.feature-radar/specs/{topic}.md`
5. **Update base.md** — if you created a file, set the specs count in Tracking Summary to the actual number of files
6. **Report** — say what was saved, where, and its classification. Do not wait for confirmation; the user can correct it afterwards.

## File Format

Use the format defined in `references/SPEC.md` § 3.4 (`specs/{topic}.md`).

## Guidelines

- One topic per file. If the learning spans multiple topics, create multiple files.
- Name files by the pattern, not by the feature that produced it.
  - Good: `yaml-config-merge.md`, `symlink-vs-copy-tradeoffs.md`
  - Bad: `audit-feature-learnings.md`, `v2-refactor-notes.md`
- Append to existing files when the new learning extends a known topic.
- Keep it concise — future readers need the insight, not the full story.

## Example Output

```
→ Created specs/symlink-vs-copy-tradeoffs.md (Decision)
→ Updated base.md: specs 2 → 3
```

## Completion Summary

Do not use the full template. Reply in one to three lines: the file, its classification, and the lesson in one sentence.
