# Catch-Up — Reconcile Tracked Items with the Code

Development usually happens in a different session from the one that created the opportunity, and nobody remembers to report back. Catch-up finds that work so the user only has to confirm it.

## 1. Find what changed

Read `**Last Reconciled**` from the Tracking Summary in `base.md`, then pick the matching case:

| Situation | What to inspect |
|-----------|-----------------|
| Commit recorded and `git cat-file -e {commit}^{commit}` succeeds | `git log --stat {commit}..HEAD -- . ':!.feature-radar'` |
| No commit recorded, or it no longer exists (rebase, shallow clone) | Every open item against the current code, with `git log` as supporting evidence |
| Not a git repository | Every open item against the current code |

Also check:

- `git status --short` — uncommitted work
- `git branch --no-merged HEAD` — work on other local branches or worktrees
- `opportunities/` files with an `**Implemented**` line — a development session reported these as finished

If a commit is recorded and there are no new commits, uncommitted work, unmerged branches, or `**Implemented**` lines, state "No development since last reconciliation" and go to step 4.

## 2. Match changes to open items

Compare the changes with every file in `opportunities/`. A commit message or an `**Implemented**` line is a lead, not proof: open the code and check it against the item's Description.

| Finding | Proposal |
|---------|----------|
| The code on the current branch covers the Description | Archive as `Done` |
| Existing functionality already handles the use case | Archive as `Covered` |
| Part of the Description is missing | Set Status to `Partially Done` and note what remains |
| The work is uncommitted or only on another branch | Report as in progress; do not archive |
| No related code | Leave unchanged; do not list it |

If the evidence is unclear, say what is unclear instead of guessing.

## 3. Checkpoint — confirm once

Present all proposals together, then ask "Apply these updates?" The user can accept all, or answer per item.

```
Catch-up: {n} commits since {short commit or "first check"}
| # | Item | Proposal | Evidence |
|---|------|----------|----------|
| {nn} | {title} | Archive as Done | {commit}, {code path} |
| {nn} | {title} | Partially Done | {commit}; still missing: {what} |
| {nn} | {title} | In progress | {branch or uncommitted files} |
```

If nothing matched, or every match is in progress, there is nothing to confirm: report it and go to step 4.

<HARD-GATE>
Do NOT archive an item or change its Status until the user confirms.
</HARD-GATE>

For each confirmed item:

- **Archive** — create `archive/{nn}-{slug}.md` with the same number, dates, and evaluations (SPEC.md §3.2), complete all 5 checks in SPEC.md §4.3, then delete the `opportunities/` file.
- **Partially Done** — update Status and record what remains in Design Notes.

If the user rejects a proposal based on an `**Implemented**` line, remove that line so it is not proposed again.

## 4. Record the commit

After every proposal has an answer, update the Tracking Summary counts and set `**Last Reconciled**` to the full hash from `git rev-parse HEAD` and today's date. If the user postpones any proposal, leave the old value so the next run raises it again. Skip this step outside a git repository.

## 5. Development handoff note

This note asks development sessions to report finished work. It makes catch-up more precise, but catch-up does not depend on it.

If `base.md` has no `**Development Handoff**` line, ask once: "Should I add a short note to {file} so development sessions mark finished items?"

Choose `{file}` from the agent instruction files at the project root:

- Only one of `AGENTS.md` and `CLAUDE.md` exists → that file.
- Both exist → both, unless one is a symlink to or imports the other; then only the one with the content.
- Neither exists → the one the current agent reads.

If the user agrees, append this block without changing anything else in the file:

```markdown
<!-- feature-radar:start -->
## Feature Radar

Planned work is tracked in `.feature-radar/opportunities/`. When you finish an item from there, add `**Implemented**: {commit or code paths}` below its `**Effort**` line. If only part of it is finished, set `**Status**: Partially Done` instead. Do not move or delete the file; the next `feature-radar` planning run confirms and archives it.
<!-- feature-radar:end -->
```

Record the answer in the Tracking Summary as `**Development Handoff**: {file}` or `**Development Handoff**: declined`, so the question is not repeated.
