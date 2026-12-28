---
name: feature-radar
description: |
  Single entry point for feature planning. Keeps a persistent knowledge base in .feature-radar/,
  recommends what to build next, and records ideas, outcomes, lessons, and references.
  Just say what you want: "I have an idea...", "#3 is done", "remember this decision",
  "save this link". Modes: full (default), quick, evaluate, #N (one item).
  MUST use this skill whenever the user asks about feature priorities, roadmaps, or what to build,
  even if they don't say "feature radar". Use when the user wants to brainstorm or find feature
  ideas, rank or compare backlog items, reports a feature shipped, rejected, or postponed, wants
  to keep a lesson or decision from finished work, shares an article, tool, or trend worth
  tracking, or creates, checks, or edits files in .feature-radar/.
---

# Feature Radar

The user only needs to remember `feature-radar`. Work out what they want from their words; never ask them to pick or name a workflow.

## Routing

<HARD-GATE>
Decide the route from the user's argument or message BEFORE any other logic.

**Planning** — run the phases in this file:

| User says | Mode | Phases |
|-----------|------|--------|
| (nothing), `full`, "what should we build next" | full | 1-6 (all) |
| `quick` | quick | 1-3 only |
| `evaluate`, "rank the backlog" | evaluate | 5-6 only |
| `#N` (e.g. `#2`), "let's look at #2" | focus | Read opportunity N → Phase 5 (single item) → Phase 6 |

**Capture and upkeep** — read the workflow file and follow it instead of the phases:

| User says | Route | Workflow |
|-----------|-------|----------|
| "I have an idea...", "what if we..." | idea | `references/SCAN.md`, starting at Brainstorm Intake |
| "find new ideas", "scan issues", "what are we missing" | scan | `references/SCAN.md`, starting at Workflow |
| "#3 is done", "we shipped X", "drop #4", "postpone #5" | archive | `references/ARCHIVE.md` |
| "remember this decision", "what did we learn" | learn | `references/LEARN.md` |
| "save this link", "I saw X in another tool" | reference | `references/REF.md` |
| "check the files", "validate" | validate | `references/VALIDATE.md` |
| "address my notes" | notes | `references/WORKFLOW-PATTERNS.md` |

Route rules:
- The examples show intent, not required wording, and apply in any language.
- `#N` alone means focus. `#N` with an outcome ("#3 is done") means archive.
- If one message contains several requests, handle them in the order given.
- If two routes fit equally well, ask one short question about what the user wants to happen.
- Opportunity filenames are zero-padded: `#2` is `02-*.md`.
- **full**: Follow normal workflow (Phase 1-6).
- **quick**: Execute Phase 1-3, then skip to Completion Summary.
- **evaluate**: Jump directly to Phase 5-6.
- **focus (#N)**: Read `.feature-radar/opportunities/{nn}-*.md`. If catch-up just archived it, report that and stop. If not found, list available opportunities and ask user to pick. Then run Phase 5 for that single opportunity, followed by Phase 6.

Before running the route:
- `.feature-radar/` does not exist → complete Bootstrap first, then continue with the route. Exception: validate needs no Bootstrap.
- Planning or scan → complete "Subsequent Runs".
- Other routes → skip catch-up, so a quick note stays quick.
- `base.md` has a `## Waiting for You` section → handle it per `references/DIRECTIVES.md`, "When Nobody Can Answer".

State the route before proceeding: "Mode: {mode or route}"
</HARD-GATE>

All `references/` and `scripts/` paths are relative to the directory that contains this SKILL.md, not to the user's project.

## Bootstrap (First Run)

If `.feature-radar/` does not exist at the project root, create it:

```
.feature-radar/
├── base.md
├── archive/
├── opportunities/
├── specs/
└── references/
```

Then generate `base.md` by completing the following:

<HARD-GATE>
Complete ALL steps before presenting base.md to the user:

1. **Detect stack and architecture** — start from `go.mod`, `package.json`, `Cargo.toml`, `pyproject.toml`, then the code they point to.
2. **Map structure** — identify entry points, core logic, tests, docs, and configuration across the top-level directories.
3. **Extract features** — from exports, commands, API routes, or public functions, described by what the implementation does.
4. **Find inspiration sources** — read README, CONTRIBUTING, docs/ for related projects and communities
5. **Verify with user** — present the generated base.md and ask: "Does this accurately describe your project?"
</HARD-GATE>

After presenting base.md, support iterative refinement per `references/WORKFLOW-PATTERNS.md`.

<HARD-GATE>
Do NOT proceed to the requested route until the user approves base.md. The only exception is a run where nobody can answer: follow "When Nobody Can Answer" in `references/DIRECTIVES.md`.
</HARD-GATE>

### base.md Template

Generate `base.md` following the structure defined in `references/SPEC.md` (sections 2-5).
Read `references/SPEC.md` first, then fill `{placeholders}` with project-specific analysis.

Key sections to generate:
- **Project Context** — detected language, architecture, key feature areas, core philosophy, inspiration sources
- **Feature Inventory** — implemented features table + value & innovation landscape table
- **Tracking Summary** — counts per category (start at 0), plus `**Last Reconciled**` set to the current commit
- **Ranking** — generated by `scripts/ranking.sh`; do not write it by hand
- **Directory Layout** — tree view
- **Classification Rules** — per references/SPEC.md §3.2-3.5
- **Maintenance Workflow** — feature flow between directories
- **Archive Extraction Checklist** — per references/SPEC.md §4.3

After creating the directory, ask the user:
**"Should I add `.feature-radar/` to `.gitignore`?"**
(Recommended if the tracking data is internal and shouldn't be committed. Mention the trade-off: ignored files are missing from other worktrees, clones, and cloud sessions.)

Then offer the development handoff note per `references/CATCH-UP.md` step 5.

## Subsequent Runs

For planning and scan, when `.feature-radar/` already exists:
1. Read existing `base.md` — do NOT overwrite
2. Run reconciliation per `references/DEEP-READ.md` steps 2-6
3. Run catch-up per `references/CATCH-UP.md` — find work finished in other sessions and confirm updates with the user
4. Continue with the phases for the detected mode

## Behavioral Directives

<HARD-GATE>
Read and follow `references/DIRECTIVES.md`.

Additional directives for the planning phases:
- **Do not skip phases outside mode rules** — follow the Routing and Phase execution HARD-GATEs. For conditional phases, state the skip condition check result before deciding to skip.
- **Reconcile on subsequent runs** — see "Subsequent Runs" section above.
</HARD-GATE>

## Workflow

Execute phases in order.

<HARD-GATE>
Phase execution rules (mode-dependent):

**full mode** (default):
- Phase 1-3: ALWAYS execute.
- Phase 4: Skip ONLY if no documentation directory exists.
- Phase 5-6: Skip ONLY if no open opportunities exist.

**quick mode**:
- Phase 1-3: Execute. Stop after Phase 3 → Completion Summary.

**evaluate mode**:
- Phase 1-4: Skip (reconciliation already done in Subsequent Runs).
- Phase 5-6: Execute. Skip ONLY if no open opportunities exist.

**focus mode (#N)**:
- Phase 1-4: Skip.
- Phase 5: Evaluate the single targeted opportunity only.
- Phase 6: Propose for that opportunity only.
</HARD-GATE>

### Phase 1: Scan & Classify

1. Read the sources that exist: idea or roadmap files, user feedback, the issue tracker, recent pull requests and commits, and TODOs in the code
2. Cross-reference each entry against the codebase
3. Classify:
   - **Done / Covered / Rejected / N/A** → archive
   - **Open / Partially Done** → opportunity
   - **Cross-cutting pattern** → specs
   - **External observation** → references

**Checkpoint**: Present classification results using this format, then ask "Continue to Phase 2?"

```
Phase 1 complete:
| Classification | Count | Items |
|---------------|-------|-------|
| Archive       | {n}   | {list} |
| Opportunity   | {n}   | {list} |
| Spec          | {n}   | {list} |
| Reference     | {n}   | {list} |
```

### Phase 2: Archive Completed Features

For each archive candidate:

1. Create `archive/{nn}-{slug}.md`
2. Run the **Archive Extraction Checklist** (mandatory, see `references/ARCHIVE.md`):
   - Extract learnings → `specs/`
   - Derive new opportunities → `opportunities/`
   - Update references → `references/`
   - Update ecosystem trends → `specs/ecosystem-trends.md`
3. If the entry came from an editable list in this project, such as a roadmap file, mark it there as processed (strikethrough + status). For issues, pull requests, commits, and external sources, change nothing: put the link or hash in `**Ref**` or `**Implemented**` instead

### Phase 3: Organize Open Opportunities

1. Create `opportunities/{nn}-{slug}.md`
2. Set `**Created**` to today, and assess **Impact** and **Effort** realistically
3. Write an honest "Our Position" — do we actually want this?

**Checkpoint**: Present opportunities using this format, then ask "Continue to Phase 4?"

```
Phase 3 complete: {n} opportunities organized
| # | Opportunity | Impact | Effort | Our Position |
|---|------------|--------|--------|-------------|
| {nn} | {title} | High/Med/Low | High/Med/Low | {1-line stance} |
```

### Phase 4: Gap Analysis

Find implemented features that docs don't mention:

1. Scan documentation for coverage of implemented features
2. For each gap: which feature, which page should cover it, standalone guide or section

### Phase 5: Evaluate & Prioritize

Read each item's `**Tier**` and newest `## Evaluations` entry first. Score it on current evidence, then compare: when the result differs, name what changed. Do not repeat an old score without checking it.

In full and evaluate modes, also check `Deferred` items in `archive/`. If a `**Revisit when**` condition is met, tell the user and ask whether to reopen the item (SPEC.md §4.1).

| Criterion | Question |
|-----------|----------|
| **Real user demand** | Are users actually asking for this? |
| **Value uplift** | Does this meaningfully improve the user experience or unlock new possibilities? |
| **Innovation potential** | Does this introduce a creative breakthrough or unique approach? |
| **Effort / impact ratio** | Is the cost justified by the benefit? |
| **Architectural fit** | Does it align with our core philosophy? |
| **Ecosystem timing** | Is the ecosystem ready? |

Rank into tiers:
- **Build next**: High value + strong demand or innovation potential + reasonable effort
- **Build soon**: Good value + moderate demand
- **Monitor**: Low demand or premature
- **Skip**: Conflicts with philosophy or negligible value

**Record**: Write each result to its opportunity file per `references/SPEC.md` §3.6 — the `## Evaluations` entry, `**Tier**`, and `**Evaluated**`. Then refresh the ranking per `references/DIRECTIVES.md`. Do this before the checkpoint so the ranking is kept even if the session ends there.

**Checkpoint**: Present tier ranking using this format. If the user corrects a ranking, record it as a new entry per SPEC.md §3.6 and refresh the ranking. Then ask "Continue to Phase 6 (Propose)?"

```
Phase 5 complete:
| Tier | # | Opportunity | Demand | Value | Innovation | Effort/Impact | Fit | Timing | Since last |
|------|---|------------|--------|-------|------------|--------------|-----|--------|------------|
| Build next | {nn} | {title} | {H/M/L} | {H/M/L} | {H/M/L} | {H/M/L} | {H/M/L} | {H/M/L} | {new / unchanged / was Monitor: reason} |
| Build soon | ... | | | | | | | | |
| Monitor    | ... | | | | | | | | |
| Skip       | ... | | | | | | | | |
```

### Phase 6: Propose & Decide

For each "Build next" feature (top 1-3), present a proposal card:

```
### {nn}. {Title}
**Pitch**: {One paragraph — what value does this create?}
**Effort**: {N days} — {brief justification}
**Key decisions**:
- {decision 1}
- {decision 2}
```

After all cards, ask: **"Should we enter plan mode for [feature]?"**

## Completion Summary

Follow the template in `references/DIRECTIVES.md`, with workflow name "Planning" and an additional line:
`Top recommendation: {feature name} — {one-line pitch}`

## Guardrails

- **Don't copy blindly.** Evaluate fit with YOUR architecture and users, not someone else's.
- **Don't overcount.** 1 issue with no comments = weak signal.
- **Don't undercount.** Multiple independent asks = strong signal.
- **Chase value, not features.** Ask "what problem does this solve?" before "what does this do?"
- **Be honest about effort.** Low < 1 day. Medium 1-3 days. High 1+ week.
- **Challenge deferred items.** "Deferred" ≠ "forever" — check `**Revisit when**` each time you evaluate.
