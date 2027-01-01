---
name: agents-context-router
disable-model-invocation: true
metadata:
  version: "1.2.0" # x-release-please-version
description: Manual invocation only. Set up, migrate or maintain task-specific context routing for AGENTS.md, CLAUDE.md, existing guides and OKF bundles. Run only when the user explicitly invokes agents-context-router.
---

# Agents context router

Start this workflow only when the user explicitly invokes this skill. For routine work in a routed project, follow its task table and load the relevant topics directly.

Keep only rules needed on every task in `AGENTS.md`. Load one topic for the task at hand. A second topic is useful when the task spans both.

```sh
python3 scripts/ai-context.py list
python3 scripts/ai-context.py --find E_CAPTCHA
python3 scripts/ai-context.py debugging
python3 scripts/ai-context.py check
```

Load a clear table match directly. Use `list` to discover topics and `--find` when all you have is a symbol or error code. It searches routed lines for exact text and returns locations. Load the matching topic separately.

For an ambiguous task, try `--suggest "worker failure rollback"` and verify the matches against the task table. Use `--pack debugging build-deploy --budget 8000` to reuse overlapping sections. Resolve missing requirements or an insufficient budget before proceeding. For integrations that route locally before inference, `--pack --suggest "<task>"` loads recommendations in one step. Check empty results against the shared rules.

Run `audit` to inspect uncovered headings, exemption matches and review dates. Keep intentional exclusions. Append `--explain` to a search, recommendation or packed load when several routes look plausible. Read the evidence on stderr before changing the mapping.

**Existing router?** Read the repo's `ai-context` topic and follow [maintenance](#maintaining-it-later). For a new split, follow the steps below. For a 0.x migration, read [the migration guide](references/migration.md) before replacing any files.

## New project setup

### 1. Measure

For each client, check the repo root and a typical deep working directory. Identify the instructions actually loaded there, including inherited and scoped rules, overrides and imports (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md` as applicable). Sum file bytes per client and directory with `wc -c`. Exclude unrelated siblings and count each load once. List mandatory first reads separately. Label estimates and compare with the client's known limit in matching units.

Before moving files, estimate the same totals with a draft kernel including hard limits, the topic table, verification commands and any required adapters. If a split saves little, recommend keeping the rules in place. If the owner still wants routing, use the smallest useful kernel.

Pick three real tasks (for example a routine change, a failure and a cross-topic task). Record the documents each needs today, including any extra reads after startup. Reuse these tasks in step 6.

Keep a backup of each original outside the repo (or rely on git), because step 3 moves text and you will diff against it.

Compare instructions across agents before merging them. Surface conflicting rules to the owner. Coordinate moves with active sessions so they can find the new paths. Keep temporary progress in the tracker.

### 2. Choose sources and classify sections

Use `wiki/` for new guides by default. First look for an existing guide in the project. If `docs/deploy.md` already explains rollback, point the topic at its `Rollback` heading. Leave the guide in place and keep one copy of the procedure.

Keep an existing knowledge base in its original directory. Set `wikiDir` only when the whole directory should be checked for unrouted pages. For an Open Knowledge Format (OKF) bundle, [reuse its pages, indexes and logs](references/okf.md). Adapt paths and links in the templates to the chosen layout. The config stays at `wiki/ai-context.json` unless `AI_CONTEXT_CONFIG` selects another file.

Read each instruction file in full and classify its sections before moving anything.

| Bucket | Test | Goes to |
|---|---|---|
| **Kernel** | Would a wrong action happen on *any* task if the agent did not know this? Examples: hard limits, safety rules, language rules, where outputs may go, the rule that says when to load a topic. | `AGENTS.md` |
| **Topic** | Needed only for a particular task, such as deployment or debugging. | Existing files or sections, or a new `wiki/<topic>.md` |
| **History** | Dated milestone logs, acceptance runs, "what we did in M3". | The project archive (default `wiki/history/`) |
| **Human** | Intro, screenshots, setup for people. | `README.md` |

Some text changes buckets. A lesson belongs in its task topic unless an agent would act wrongly on an unrelated task without it. Only then promote a one-line kernel rule, keeping its procedure in the topic. Do not equate an important lesson with an always-needed rule. A history section that is still the operating manual (a "Usage" section in a milestone log) stays in history, and a topic references its exact heading.

### 3. Move, then write

1. **Before moving any log, pull out the live rules hidden in it.** Old logs often contain a rule that is still in force, written as an aside ("note: never run X on shared"). Once the log moves to history, no agent will ever see that rule again. Grep each log for imperative words in every language it uses, for example `never|always|must|do not|don't|warning|note:|avoid|forbidden|required`. For each hit that is still valid, copy it as a one-line rule into the kernel (if it applies to every task) or into its topic. List every promoted rule in your report.
2. Keep existing archives and generated logs in place. Move milestone logs from always-loaded instructions to the project archive **verbatim**, in their original language. Update relative links for the new location. If a target no longer exists, keep the link text, drop the link, and list it in your report.
3. Design topics around **tasks the agent will be doing**, not around the old file order. Create only topics with a distinct use case. Each one gets a kebab-case name and a single "use when…" line. Ask: "an agent is about to do X; which pages must it see?"
4. Move only instructions that need a new home. Preserve their wording first, then remove duplication. Use `assets/AGENTS.kernel.md` for the kernel. Keep the project's language rules, hard limits, verification commands, topic table and the rule to update docs when behavior changes. Replace sample policies and placeholders with project facts.
5. Keep the intro, quickstart and a link to the project’s index (default `wiki/README.md`) in the human README.

### 4. Wire the router

1. Unless using a shared installation, copy `scripts/ai-context.py` to the same path in the project. Preserve its version marker. Choose a working Python 3.8+ command (`python3`, `python` or `py -3`) and use it consistently in docs and automation.
2. Start `wiki/ai-context.json` from `assets/ai-context.json`. Replace sample task topics with real ones. Keep `ai-context` and copy `assets/wiki-ai-context.md` to `wiki/ai-context.md` so the repo can maintain itself without this skill.
3. Give each topic a short description and a list of project-relative sources. When topics start in different sections of one page, give each a distinct description so readers can choose from `list`. Use `{"path": "wiki/build.md"}` for a whole page or `{"path": "docs/deploy.md", "heading": "Rollback"}` for a section. A unique Markdown hash heading includes its children up to the next heading of equal or higher rank. For YAML frontmatter with heading-like comments, set `"frontmatter": true` on that source.
4. Preserve existing indexes and generated files. The history index and archive default to `README.md` and `history/` under `wikiDir`. Set `routerFile` and `historyDir` to project-relative paths if they live elsewhere. For a new wiki, build `wiki/README.md` from `assets/wiki-README.md`. Index each history file. Point readers to `list` for the live catalog. Keep the task table in `AGENTS.md` with topic names in backticks.
5. Run `check`. Fix empty topics, missing sources, ambiguous headings and unlisted topics. Compare `list` with the kernel table in both directions to catch stale rows. Review links separately. Route orphan pages, index history or record deliberate exceptions under `"unrouted"` with reasons. Review any reported duplicate sources before splitting oversized topics. Default limits are 8 KiB for root instructions and 16 KiB per topic.

For shared installations, set `AI_CONTEXT_ROOT` and optionally `AI_CONTEXT_CONFIG`. Use the selected script, environment and config path throughout the kernel, manual, index and CI. Use absolute paths when changing directories and replace local links to an external config with its location. See `assets/wiki-ai-context.md` for shared installation, optional settings and troubleshooting.

#### Add the check to the existing build

Wire `check` into whatever the repo already runs on every change. Use the one that exists; do not add new tooling:

| Repo has | Add |
|---|---|
| `package.json` | `"docs:check": "python3 scripts/ai-context.py check"`, chained into `test` |
| `Makefile` | a `docs-check` target, made a prerequisite of `test` or `check` |
| `.pre-commit-config.yaml` | a local hook: `entry: python3 scripts/ai-context.py check`, `pass_filenames: false` |
| `.github/workflows/*.yml` | a step `run: python3 scripts/ai-context.py check` in the existing test job |
| none of these | add the command to the kernel's Verification block and say so in the report |

### 5. Point every agent at the kernel

- **New projects:** use `AGENTS.md` alone for shared rules by default. Claude Code 2.1.277+ supports it directly. Check [project instruction settings](https://code.claude.com/docs/en/memory#agentsmd) and verify loaded files with `/memory` when available.
- **Existing projects:** inspect `CLAUDE.md`, `.claude/CLAUDE.md` and `CLAUDE.local.md` in the working directory and its ancestors. By default any of these takes precedence over native `AGENTS.md` loading. Preserve Claude-specific rules and local overrides. Consolidate shared rules in `AGENTS.md` after resolving conflicts with the owner.
- **Compatibility:** if Claude would miss the shared rules (older version, disabled support or a retained Claude file), import `@AGENTS.md` once in the project’s root `CLAUDE.md`. Preserve existing content. Skip the import if the shared file already loads.
- **Skills and scripts are adapters.** If the repo has skills, commands or prompts that restated the old docs, cut them down to workflow steps that say "load topic X". Keep rules in the kernel and the original topic sources.

### 6. Verify and report

- Review the copied kernel and index for leftover placeholders such as `<project>`, `<Rule name>`, `<one line>` and `<build/test/lint commands>`. Keep command examples like `<topic>`. Confirm sample mappings (`build-deploy`, `debugging`) and any `unrouted` exceptions fit this project.
- Run `check` and show its output. Repeat step 1 for the same clients and working directories. Explain any increase or limit overrun.
- For each sample task, start with just the task and kernel. Record the topic choice before opening the config or wiki. Allow zero topics for shared rules alone. Run the selected commands, including one from a nested directory. Verify required steps and limits against the originals. Fix unclear triggers or missing content and repeat. Label a walkthrough as such if no fresh agent ran.
- Compare document bytes per task before and after, using the same client and directory. Sum startup files, mandatory first reads and additional text actually read (including discovery and rendered topics). Count repeated reads only if repeated in context. These are document sizes, not token measurements. Explain regressions.
- Keep evidence and status near consequential claims, following the copied manual: distinguish observed results, intended requirements, inferences and unresolved conflicts. Code describes current behavior, not permission to override a hard limit or safety rule. Surface such conflicts to the owner instead of rewriting policy to match implementation.
- Grep for links to old anchors and moved files, and fix them, including relative links inside moved logs (step 3).
- Compare the byte totals between the backup and the new tree. A large drop in total bytes, not just kernel bytes, means content was lost rather than moved. Find out where it went.

Report in the user's language:

```
## Context split
- <client, cwd> always-loaded: <before> B → <after> B (<files, limit if known>)
- Mandatory first reads: <before> B → <after> B (<files>)
- Task × 3: <task> | <topics chosen> | <before> B → <after> B | <required steps found or missing>
- Topics: <n> | largest <name> <bytes> B | <check result>
- Moved verbatim to <archive path>: <n> files (link paths updated: <n>; dead links removed: <list>)
- Content kept: <total before> B → <total after> B (<explain any drop>)
- Adapters updated: <skills/CLAUDE.md/etc>
- Self-maintenance: kernel rule <yes/no> | wiki/ai-context.md <yes/no> | check wired into <CI/test/pre-commit, or "not wired" and why>
- Follow-ups: <e.g. translate zh pages, split topic X if it grows>
```

## Maintaining it later

The project's maintenance guide and kernel rule apply during ordinary tasks. When the user explicitly invokes this skill for maintenance, load the `ai-context` topic and follow it.
- **Router version, first:** run `--version` on the repo's router and on this skill's `scripts/ai-context.py`. If the copies differ, even at the same source version, or the project lacks `--version`, tell the user both versions and that the [release notes](https://github.com/runkids/agents-context-router/releases) list what changed. Replace it only if the user agrees. First compare it with the script at its own version's Git tag (such as `v0.6.0`) and show any local changes; if you cannot get that version, say so. Compare the copied manual pages the same way, then run `check`.
- **Moving sections or changing routes:** before editing, capture all affected topic outputs. Compare them after editing and account for removed steps, even if `check` passes. If heading changes split a procedure, restore its coverage and render it again.
- **Critical instructions:** add stable exact snippets to the topic's `required` array. Run `check` and review `--diff HEAD` for changes beyond these snippets. Use saved outputs for uncommitted baselines.
- **New knowledge:** update the original guide. If no topic fits, map its relevant sections to a new topic, add its trigger to the kernel and run `check`. Create a wiki page only when the guidance needs a new home.
- **New milestone:** add the record to the configured archive and list it in the active history index. Keep the kernel for rules that apply to every task.
- **Kernel near its budget:** that is the signal to move something out, not to raise the cap.
- **Orphan failure:** map the page to a topic, index the history file, or list a deliberate exception under `"unrouted"` with a reason (human-only pages or scoped instructions loaded by cwd).
