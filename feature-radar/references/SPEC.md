# Feature Radar Data Specification

**Status**: v1

**Purpose**: Define the `.feature-radar/` data format so any AI tool can produce and consume feature radar data without reading SKILL.md files.

## 1. Overview

`.feature-radar/` is a project-local directory that stores structured feature tracking data — what exists, what's planned, what was tried, and what the ecosystem looks like. All files are Markdown with inline key-value metadata. No special tooling is required beyond a filesystem and a Markdown parser.

## 2. Directory Structure

```
.feature-radar/
├── base.md                        # REQUIRED — project context + classification rules
├── archive/                       # REQUIRED dir — terminal-state features
│   └── {nn}-{slug}.md
├── opportunities/                 # REQUIRED dir — open features not yet implemented
│   └── {nn}-{slug}.md
├── specs/                         # REQUIRED dir — cross-cutting knowledge
│   └── {topic}.md
└── references/                    # REQUIRED dir — external observations
    └── {topic}.md
```

All four subdirectories MUST exist, even if empty.

## 3. File Formats

### 3.1 base.md

The root document. Describes the project and defines classification rules.

**Required sections** (in order):

| Section | Purpose |
|---------|---------|
| Project Context | Language, Architecture, Key Feature Areas, Core Philosophy, Inspiration Sources |
| Feature Inventory | Implemented Features table + Value & Innovation Landscape table |
| Tracking Summary | Counts per category (see table format below) |
| Ranking | Optional. Generated table of all open opportunities (see below) |
| Waiting for You | Optional. Questions from a run where nobody could answer (see below) |
| Directory Layout | Visual tree of `.feature-radar/` |
| Classification Rules | Definitions for archive/, opportunities/, specs/, references/ |
| Maintenance Workflow | How features flow between directories |
| Archive Extraction Checklist | 5-check checklist (see section 4.3) |

**Tracking Summary table format:**

```markdown
| Category | Count | Description |
|----------|-------|-------------|
| archive/ | {n} | Completed, covered, rejected, or deferred features |
| opportunities/ | {n} | Open features not yet implemented |
| specs/ | {n} | Cross-cutting patterns and architectural decisions |
| references/ | {n} | External observations, inspiration, and ecosystem analysis |
```

Counts MUST reflect the actual number of files in each directory.

**Tracking Summary metadata** (optional, below the table):

```markdown
**Last Reconciled**: {full commit hash} ({YYYY-MM-DD})
**Development Handoff**: {file containing the handoff note, or `declined`}
```

`Last Reconciled` is the commit up to which `opportunities/` has been checked against the code (see section 5). Omit it outside a git repository.

**Ranking section** (optional):

```markdown
## Ranking

<!-- ranking:start -->
| Tier | # | Opportunity | Status | Impact | Effort | Evaluated |
|------|---|-------------|--------|--------|--------|-----------|
| {tier or `Not evaluated`} | {nn} | [{title}](opportunities/{nn}-{slug}.md) | {status} | {impact} | {effort} | {date or `—`} |
<!-- ranking:end -->
```

The lines between the markers are generated from `opportunities/` by `scripts/ranking.sh`. Never edit them by hand: change the opportunity file and run the script. Rows are ordered by tier, then number. Status reads `Awaiting confirmation` when the item has an `**Implemented**` line.

**Waiting for You section** (optional):

```markdown
## Waiting for You

- {YYYY-MM-DD}: {question}. Proposal: {what will happen if the user agrees}. Evidence: {commit, code path, or file}
```

Remove an entry once the user has answered it, and remove the section when it is empty.

**Feature Inventory — Implemented Features table:**

```markdown
| Feature | Code Path | Docs Coverage |
|---------|-----------|---------------|
| {feature} | {path} | {✓ documented / ✗ undocumented} |
```

**Feature Inventory — Value & Innovation Landscape table:**

```markdown
| Capability | Current State | Best-in-Class Reference | Opportunity |
|------------|---------------|------------------------|-------------|
| {capability} | {✓/✗/partial} | {who does it well} | {room for improvement or innovation} |
```

### 3.2 archive/{nn}-{slug}.md

A feature in terminal state.

**Filename**: `{nn}-{slug}.md` where `{nn}` is a zero-padded two-digit sequential number and `{slug}` is a lowercase kebab-case identifier.

**Template:**

```markdown
# {nn}. {Feature Name}

**Status**: {status}
**Ref**: {upstream issue/PR links, if any}
**Implemented**: {code paths / commits, if Done}
**Created**: {YYYY-MM-DD}
**Archived**: {YYYY-MM-DD}
**Revisit when**: {condition or date, if Deferred}

## Description
{What the feature does and why it was requested}

## Implementation Notes
{Key decisions, trade-offs, and anything future maintainers should know}

## Evaluations
{Moved unchanged from the opportunity, if it had any — see section 3.6}
```

**Fields:**

| Field | Required | Values |
|-------|----------|--------|
| Status | YES | `Done` \| `Covered` \| `Rejected` \| `N/A` \| `Deferred` |
| Ref | NO | URL(s) to issues, PRs, or external references |
| Implemented | NO | Code paths or commit references (expected when Status is `Done`) |
| Created | NO | Date the item was first recorded, kept from the opportunity |
| Archived | NO | Date it reached this status |
| Revisit when | If `Deferred` | Condition or date that should reopen the question |

**Status enum definitions:**

- **Done** — fully implemented and working
- **Covered** — existing functionality already handles the use case
- **Rejected** — decided against implementing
- **N/A** — not applicable to the project's architecture
- **Deferred** — valuable but postponed; MUST include rationale and re-evaluation conditions

### 3.3 opportunities/{nn}-{slug}.md

An open feature not yet implemented.

**Filename**: Same convention as archive — `{nn}-{slug}.md`.

**Template:**

```markdown
# {nn}. {Feature Name}

**Status**: {status}
**Impact**: {impact}
**Effort**: {effort}
**Implemented**: {code paths / commits, only when finished and awaiting archival}
**Ref**: {upstream issue/PR links, if any}
**Created**: {YYYY-MM-DD}
**Tier**: {tier from the latest evaluation}
**Evaluated**: {YYYY-MM-DD of the latest evaluation}

## Description
{What the feature does and the problem it solves}

## Design Notes
{Implementation considerations, architectural constraints, dependencies}

## Our Position
{Honest assessment — do we actually want this? Why or why not?}

## Evaluations
{See section 3.6}
```

**Fields:**

| Field | Required | Values |
|-------|----------|--------|
| Status | YES | `Open` \| `Partially Done` \| `Low Priority` |
| Impact | YES | `High` \| `Medium` \| `Low` |
| Effort | YES | `Low` \| `Medium` \| `High` |
| Implemented | NO | Code paths or commit references. Marks work reported as finished but not yet confirmed and archived |
| Ref | NO | URL(s) to issues, PRs, or external references |
| Created | NO | Date the item was first recorded |
| Tier | NO | `Build next` \| `Build soon` \| `Monitor` \| `Skip`. Absent until evaluated |
| Evaluated | NO | Date of the latest evaluation, including one that changed nothing. Present whenever `Tier` is |

Write `Created` on every new item. For an older file without it, use the date the file was first committed, or leave it out; never guess.

**Effort guidelines:**

- **Low** — less than 1 day
- **Medium** — 1-3 days
- **High** — 1+ week

### 3.4 specs/{topic}.md

Cross-cutting knowledge: patterns, decisions, pitfalls, techniques.

**Filename**: `{topic}.md` — named by the pattern/concept, NOT by the feature that produced it. Examples: `yaml-config-merge.md`, `symlink-vs-copy-tradeoffs.md`. Counterexamples (bad): `audit-feature-learnings.md`, `v2-refactor-notes.md`.

**Template:**

```markdown
# {Topic}

## Context
{What was being built or solved}

## {Classification}
{The reusable knowledge — this section heading matches the classification type}

## Why It Matters
{When future work would benefit from this}
```

**Classification** (exactly one per file):

| Type | Definition |
|------|-----------|
| Pattern | Recurring solution worth replicating |
| Decision | Architectural choice with rationale |
| Pitfall | Mistake or dead end to avoid |
| Technique | Implementation approach that worked well |

The second section heading MUST be one of: `## Pattern`, `## Decision`, `## Pitfall`, `## Technique`.

One topic per file. If a learning spans multiple topics, create multiple files. Append to an existing file when new learning extends a known topic.

### 3.5 references/{topic}.md

External observations, inspiration, ecosystem trends, and research findings.

**Filename**: `{topic}.md` — named by the subject being tracked, NOT by the event. Examples: `vercel-skills-ecosystem.md`, `agent-path-conventions.md`, `cli-ux-patterns.md`. Counterexamples (bad): `2026-02-18-update.md`, `interesting-finding.md`.

**Template:**

```markdown
# {Topic}

> {One-line summary of what this reference tracks}

## {Date} — {Entry Title}

**Source**: {URL}

{What happened and why it matters to us}

**Implications**:
- {What this means for our project}
```

**Structure rules:**

- Each file tracks a **subject** (e.g., a project, a pattern, an ecosystem trend)
- New observations are appended chronologically as new `## {Date} — {Entry Title}` sections
- Do NOT create a new file per observation — append to the existing subject file
- Always include source URL and date for traceability
- Date format: `YYYY-MM-DD`

### 3.6 Evaluations

The `## Evaluations` section records how an item was ranked and why, newest first, so a later session can see the reasoning and what changed since.

```markdown
## Evaluations

### {YYYY-MM-DD} — {Tier}

| Demand | Value | Innovation | Effort/Impact | Fit | Timing |
|--------|-------|------------|---------------|-----|--------|
| {H/M/L} | {H/M/L} | {H/M/L} | {H/M/L} | {H/M/L} | {H/M/L} |

**Why**: {the evidence that decided the tier, and what changed since the previous entry}
**Would change if**: {what would move it to another tier}
```

- `H` is always favorable: `H` for Effort/Impact means a lot of benefit for the cost.
- Add an entry when the tier or any score changes. If nothing changed, only update `**Evaluated**`.
- Never rewrite or delete an older entry. If a score or tier changes again on the same day, add another entry with the same date above the earlier one.
- `**Tier**` MUST match the newest entry.
- If the user overrides the ranking, add an entry with their tier and say in `**Why**` that it was their decision.

## 4. Lifecycle

### 4.1 Status Transitions

```
opportunities/              archive/
┌─────────────┐            ┌─────────────┐
│ Open        │───────────→│ Done        │
│ Partially   │            │ Covered     │
│   Done      │            │ Rejected    │
│ Low Priority│            │ N/A         │
└─────────────┘            │ Deferred    │
                           └─────────────┘
```

- Features flow from `opportunities/` to `archive/` when they reach a terminal state.
- Features may also be created directly in `archive/` if already resolved at discovery time.
- `Deferred` items MUST be periodically re-evaluated. "Deferred" is not permanent — include rationale and conditions for re-evaluation in `**Revisit when**`.
- A `Deferred` item can return to `opportunities/` when the user agrees. It keeps its number, `Created` date and evaluations; set Status to `Open`, assess `**Impact**` and `**Effort**` again, and remove `**Archived**` and `**Revisit when**`.

### 4.2 Numbering

- `{nn}` is a sequential number shared across `opportunities/` and `archive/`.
- Numbers are zero-padded to two digits (e.g., `01`, `02`, ... `99`).
- When archiving from `opportunities/`, **keep the same number**. The file moves; the number does not change.
- New items receive the next number after the highest existing number across both directories.

### 4.3 Archive Extraction Contract

Every time an opportunity moves to `archive/`, ALL 5 checks MUST be performed:

```
□ archive/{nn}-{slug}.md created with correct status
□ Extract learnings      → specs/{topic}.md (create or append)
□ Derive new opportunities → opportunities/{nn}-{slug}.md (create if found)
□ Update references       → references/{topic}.md (update if relevant)
□ Update ecosystem trends → specs/ecosystem-trends.md (update if relevant)
```

Each check requires an explicit finding. Acceptable responses:

- "No learnings to extract"
- "New opportunity identified: {description}" (create the file)
- "No reference updates needed"
- "No ecosystem trend changes"

Skipping any check without a stated finding is a spec violation.

## 5. Reconciliation

To verify state consistency, perform:

**Count verification:**

1. Count actual files in `archive/`, `opportunities/`, `specs/`, `references/`
2. Compare with counts in `base.md` Tracking Summary table
3. If mismatch: update `base.md` counts

**Code verification:**

1. Compare `opportunities/` with commits made since `Last Reconciled`, or with the current code if no commit is recorded
2. Treat an `**Implemented**` line as a claim to verify, not as proof
3. Archive an item or change its Status only after the user confirms
4. Update `Last Reconciled` once every proposed change has been answered

**Extraction audit:**

1. For each file in `archive/`, verify the extraction checklist was completed
2. Missing extractions (no corresponding specs/, no derived opportunities noted) indicate incomplete archival

## 6. Interoperability

- All files are plain Markdown (`.md`)
- Metadata uses inline bold key-value pairs (`**Key**: Value`), not YAML frontmatter
- No special tooling required — readable and writable with any text editor or Markdown parser
- To programmatically parse metadata, match lines of the form `**{Key}**: {Value}`
- File discovery: list directory contents; filenames encode the numbering and slug
- The format is designed for AI tools that operate on filesystems and produce/consume Markdown
