# AI Context Router

Run `python3 scripts/ai-context.py ai-context` for this standalone manual. `--version` identifies the copied router without a config. Skill updates leave it untouched. Compare local changes before replacing the script and keep the config and docs.

## Layers

1. **Kernel:** root `AGENTS.md` gives every agent universal rules and topic triggers.
2. **Scoped instructions:** route nested `AGENTS.md` files or give an `"unrouted"` reason when agents load them by cwd.
3. **Topics:** `wiki/ai-context.json` (or `AI_CONTEXT_CONFIG`) maps local topics to files or exact headings. `scripts/ai-context.py <topic>` prints those sections.
4. **History:** keep original-language milestone logs in the archive (`historyDir`) and list each in the index (`routerFile`). The default layout uses `wiki/history/` and `wiki/README.md`. Logs never load by default.

## Load context

Run commands from the project root. From `wiki/`, use `python3 ../scripts/ai-context.py list`. For shared installations, use absolute paths for the script, root and config when changing directories.

Load a clear table match directly. Use `python3 scripts/ai-context.py list` to discover topics. If you know only a symbol, `python3 scripts/ai-context.py --find <symbol>` reports its first matching line per topic. Search is literal and case-sensitive. A miss prints nothing. Read failures stop the entire request.

For an ambiguous task, try `python3 scripts/ai-context.py --suggest "worker failure"`. It ranks up to three topics by matching terms in names, optional topic `aliases` (a list of strings), descriptions, headings and routed text. Each recommendation adds a matched term. Ranking favors shorter guides and filters weak matches in long prompts. A matching shared rule can make extra topics unnecessary. Use aliases for translations. Verify the choices before loading them. The estimate includes separators and excludes the final newline.

Use `python3 scripts/ai-context.py --pack debugging build-deploy --budget 8000` to reuse repeated or nested sections in source order. Conflicting orders can require repeats. The optional limit counts UTF-8 stdout bytes including markers and the final newline. Statistics go to stderr. An insufficient budget or missing requirement fails without emitting context.

For single-call integrations, run `python3 scripts/ai-context.py --pack --suggest "worker failure" --budget 8000` locally before inference. Send the task, shared rules and stdout once. Topic names and diagnostics stay on stderr. Empty stdout with exit 0 means no recommendation. Check whether the shared rules suffice before proceeding.

Load one topic by name. Multiple names print in order, including repeated sources. Edit the files named in the output comments.

## When docs must change

Update docs **in the same change** that makes them stale:

| You did this | Update this |
|---|---|
| Changed behaviour a topic describes | The original source named in the topic output |
| Found a descriptive claim that contradicts code/tests | Verify and fix the stale description; report the evidence |
| Code conflicts with a hard limit, safety rule or intended requirement | Surface the conflict to the owner; do not weaken the rule to match code |
| Learned a lesson the hard way | Keep it in its topic; promote a one-line kernel rule only if every task needs it |
| Finished a milestone | Add a record to the configured archive and one row to its index |
| Added a new kind of recurring task | Map the relevant sources in the config and add a task row in `AGENTS.md` |
| Added a nested `AGENTS.md` | Map it in some topic, or record a reason-bearing exception if loaded by cwd |

Leave volatile state (progress counts, this week's owners, today's blocker) in the tracker, not the docs.

## Evidence and review

For consequential claims (safety, compatibility, limits or verification), keep a nearby source path/heading, test or decision reference, its revision/date when relevant, and status: observed, intended, inferred or unresolved. Distinguish a recorded test result from a current guarantee. Reuse existing evidence; no new metadata system is needed.

When a topic is incomplete, stale or contradictory, follow its source comments and inspect the relevant raw file, code, tests or decision. Load only what resolves the gap. Record unresolved conflicts rather than silently treating implementation as policy.

Before moving text, changing heading levels or editing a route, capture each affected topic with `python3 scripts/ai-context.py <topic>`. Include every topic that uses the edited page. Keep the output outside the wiki. After editing, run the same commands and compare the text. Account for each removed instruction, especially limits, verification and rollback steps. If the original output is unavailable, report that gap.

For example, a new `## Recovery` after `## Deploy` moves rollback steps out of a route selecting `Deploy`. Both headings still exist and `check` can pass. Keep recovery under `### Recovery` or map the new section explicitly if deployment still needs it. Verify the rendered procedure against its source.

Add `"required": ["make rollback ENV=prod"]` beside a topic's `sources` to make `check` and `--pack` fail when the selected text loses a case-sensitive single-line substring. Source labels do not count. A matching example or comment can still pass. Review the surrounding procedure.

Use `python3 scripts/ai-context.py --diff HEAD` to compare all topics with a local commit, including route changes. Both versions use the current renderer. Review lost baseline requirements and multi-word inline code. A location in another configured guide may be a pre-existing example. A missing match can mean an edit, deletion or move outside configured documents. Differences exit 0, read errors exit 1. The baseline needs tracked regular files and config under the project root. For symlinks, external configs or uncommitted baselines, compare saved output instead.

## Adding or changing a topic

1. Name the topic after a recurring task. Reuse existing guides in place. Create a page in `wiki/` only for instructions that need a new home.
2. Map the sources in the active config. Use paths relative to the project root and exact headings for large pages.
3. Add a row to `AGENTS.md` with the topic name in backticks and a specific task trigger. The wiki index points to `list` and keeps the history table.
4. Run `python3 scripts/ai-context.py check`, then render the topic and read it as an agent would.

For example, add this entry to the `topics` object:

```json
{
  "debugging": {
    "description": "Investigate a failed deployment.",
    "sources": [
      {"path": "wiki/debugging.md"},
      {"path": "docs/deploy.md", "heading": "Rollback"}
    ]
  }
}
```

This topic loads the debugging guide and the rollback procedure from the original deployment guide. Other ordinary pages in `docs/` need no routes under the default layout. Nested `AGENTS.md` files still have their own coverage check.

If `docs/` is the knowledge base and you want to check the whole directory for unrouted pages, set `"wikiDir": "docs"`. The default index and archive then become `docs/README.md` and `docs/history/`. Set `routerFile` or `historyDir` to use different paths. If you keep the old archive after changing `wikiDir`, update bare index entries like `history/m1.md` to project-relative paths like `wiki/history/m1.md`. The config stays at `wiki/ai-context.json` unless you set `AI_CONTEXT_CONFIG`.

Omit `heading` to load a whole file. For a section, use the exact text of a top-level Markdown hash heading. A section includes subheadings until the next heading of the same or higher rank. Missing and duplicate headings fail. For an unknown topic or missing heading, the router may suggest a spelling. It never loads a guess.

A source can set `"frontmatter": true` to ignore a closed opening metadata block during heading selection. To omit metadata from whole-file output and budgets, set `"stripFrontmatter": true` on that source or as a project default. The source overrides the default. Opening and closing delimiters must start in column zero (`---` to `---` or `...`). Inspect horizontal rules before opting in. Without an explicit topic description, `list` looks for a one-line description in the first source’s frontmatter.

If two topics start in different sections of one page, both can inherit “Service tasks” from that page. Give each its own `description`, such as “Start the service” and “Stop the service”. Run `list` to confirm you can tell them apart.

## Review coverage

Run `python3 scripts/ai-context.py audit` for the same validation and exit status as `check`, plus advisory output. A pre-existing topic named `audit` still loads normally. Review these items before changing routes.

- A topic with only Markdown hash headings may be missing instructions. Review all its sources together. Empty source lists and selections with no body after the selected heading still fail validation.
- If a topic uses the configured kernel, check what the client already loads at startup. `--pack ... --explain` flags the same overlap alongside the source cost. The router keeps the requested text and charges its bytes in full.
- On partially selected pages, the report counts top-level Markdown hash headings inside any selected range. A parent covers its descendants. A whole page covers all headings. A heading outside those ranges can be intentional. Review the page before adding it.
- Inspect the paths under every `unrouted` pattern, including rules with zero matches. A file matching two rules appears under both. Compare reports across revisions to spot new exemptions.
- Check whether a regular, non-symlink `AGENTS.override.md` beside a routed `AGENTS.md` changes the instructions a client loads. An intentional override can be listed in `unrouted`. The router never substitutes the sibling.
- Review single-line Markdown references such as `[Go][ref]` or `[Go][]`. Both `audit` (per topic) and `--pack ... --explain` (combined output) flag same-page definitions left outside a heading selection and conflicting destinations for a used label. Move the definition into the selection, rename a label or use an inline link. This heuristic skips shortcut references and does not validate link targets.
- Look for duplicated descriptions, low remaining budgets, possible Markdown headings inside stripped metadata, a leading BOM or a top-level code fence left open before another source. Close fences explicitly and save routed files as UTF-8 without BOM. The router leaves the text intact.

Optional top-level frontmatter fields use the same single-line string subset as `description`. Set `status` to `draft`, `deprecated` or `archived` to flag a source. Use `owner` for review contact and `superseded_by` for a replacement. With YYYY-MM-DD dates, a future `last_verified` or a past `review_after` prompts review against the local calendar. Dates are explicit. File timestamps never decide whether to load a page.

Append `--explain` at the end for diagnostics on stderr. With `--find`, compare all selected matching lines and the cost of loading each topic alone, including its final newline. With `--suggest`, inspect matching fields. Ranking normalizes NFC and boosts exact uppercase or underscore identifiers. With `--pack`, the final owner pays for a reused range. Costs include source markers, with separators and the final newline listed separately. Conflicting order can require repeated output. Check the reported boundaries before combining guides.

## Fixing check failures

- Keep the kernel under 8 KiB and each topic under 16 KiB by default. If removing one exact repeat would bring a topic within budget, `check` names both positions in `sources`, starting at zero. Review the repeat before splitting the topic. The router loads every configured source.
- Kernel size counts file bytes including CRLF. Topic size counts rendered UTF-8 text with LF line endings and source comments. The final CLI newline and separators between requested topics are outside that budget.
- Compare `list` with the kernel task table in both directions. `check` looks for each configured name in backticks. It ignores HTML comments and fenced code blocks at the top level and inside list items. Look for obsolete rows manually. Choose a nonempty name without leading or trailing whitespace. The commands `list`, `check` and `--version` are reserved.
- A topic needs content in at least one source after any frontmatter removal. Source markers, blank lines and the selected heading alone do not count.
- Keep sources, instructions and the wiki index inside the project. Correct missing paths or select a unique heading. Inspect the rendered topic and verify relative links separately. The router checks routing and coverage only.
- Route every wiki page except the index and history. In the index, give each history file its full wiki-relative or project-relative path, such as `history/Week One.md`. Markdown links resolve from the index directory, as in `[Week One](history/Week%20One.md)`.
- Discovery ignores case for Markdown extensions and nested `AGENTS.md` filenames. Route nested instructions or explain exceptions in `"unrouted"`, for example `{"packages/*/AGENTS.md": "Loaded by the client in that directory."}`.
- Patterns in `unrouted` and `skipDirs` are project-relative, with an optional leading `./`. They match literally or as case-sensitive globs. A star crosses directory separators.
- Use `"skipDirs": ["projects/*/artifacts"]` for bulky trees without instructions. Outside the wiki the walk skips hidden folders, node_modules, dist, build, vendor and target. It never enters .git or follows directory symlinks. Explicit sources still load.

## Shared installation

Set `AI_CONTEXT_ROOT` to the project and optionally `AI_CONTEXT_CONFIG` to an external JSON file. Relative overrides resolve separately from the working directory. Sources always resolve from the project. Use the same environment and commands in the kernel, wiki index and CI.

```sh
AI_CONTEXT_ROOT=/work/repo AI_CONTEXT_CONFIG=/work/settings/router.json python3 /opt/tools/ai-context.py check
```

## Skills

Skills can run checks and automate steps. No rule may live only in a skill; this page and the kernel must suffice without one.
