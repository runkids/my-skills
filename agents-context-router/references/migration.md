# Moving from the 0.x router to 1.0

The 1.x router works with one project root at a time. Its core operations are `list`, `--find`, loading a topic by name and `check`. Run `--help` for the other commands in your version.

A copied script belongs to its project. Updating the skill does not replace it.
Keep the original script, configuration, manuals and CI commands together until you have verified the new output. Compare local modifications before replacing anything. A source version alone may not distinguish two development copies.

## Before switching

1. Record the old `list`, `check` and the output of representative tasks. Inspect automation, aliases and environment variables. Check for a second script shared by other projects.
2. Try the new script with a **copy** of the configuration. Set `AI_CONTEXT_ROOT` to the project and `AI_CONTEXT_CONFIG` to the copy. Correct duplicate JSON keys before testing. Empty legacy defaults such as `"mounts": {}` and `"indexed": []` still work.
3. Address each active legacy option. The core stops with a migration message instead of silently ignoring it. If a workflow still requires a retired feature, keep the original router for that project.

| Previous behavior | Migration |
| --- | --- |
| `mounts` and `kb/guide` | Run the router separately for each root with its own config and unqualified topic names. Run both checks in CI. Update callers and review nested instructions reported by the outer check. |
| `indexed` | Map relevant files directly as topic sources. Keep any inventory checks for other files in a separate documentation job. |
| Markdown link validation | Check moved links separately. The core validates source paths and exact headings, not links inside the text. This change applies even with no optional settings. |
| `warnings`, `check --strict` | Move required policy checks to a separate job before removing these options. Plain `check` covers routing, byte limits and orphans. |
| `okfReservedPages` | Add deliberate exceptions to `unrouted` with reasons, or map those pages. |
| `compactPathLinks` | Keep the Markdown as authored. Recheck topic sizes if paths used to be shortened. |
| `AI_CONTEXT_LOG` | Unset it. Move usage reporting to the caller if required. |
| `list --json`, `check --json`, `--preview --json` | Use the check exit code for pass/fail. There is no replacement JSON schema. Keep the old router for consumers that need structured output. |
| `--dedupe` | Use `--pack <topic>...` (1.1.0 and later) to reuse repeated or nested sections. Conflicting source orders can still require repeats, and missing `required` text fails the command. Loading several topics by name preserves repeats. |

## Example for a former mount

For `"mounts": {"kb": {"root": "modules/kb-core"}}`, try these from the project root after preparing each configuration. Clear any inherited outer config override, or select the module’s own custom config explicitly.

```sh
AI_CONTEXT_ROOT=modules/kb-core AI_CONTEXT_CONFIG= python3 scripts/ai-context.py list
AI_CONTEXT_ROOT=modules/kb-core AI_CONTEXT_CONFIG= python3 scripts/ai-context.py guide
AI_CONTEXT_ROOT=modules/kb-core AI_CONTEXT_CONFIG= python3 scripts/ai-context.py check
```

Keep the old mount manual until its instructions are no longer needed. When retiring it, remove its topic and table rows together and archive the page outside the wiki, or give it an explicit exception.

## Verify and roll back

Run `list`, `--find` with a known symbol, the affected topics and `check` on each root. Compare source markers, selected boundaries, hard limits and byte counts. Review Markdown with nested lists, HTML or reference definitions manually. The core recognizes top-level hash headings and does not implement a full Markdown parser. Check any files outside the root and directory aliases, which may need to be moved or remapped.

Switch the script, configuration, manual and automation together only after review. To roll back, restore those saved files and environment variables together. A frozen copy of the pre-migration development tree is available in the Git repository under `legacy/0.x/`. It includes unreleased changes. Use the corresponding release tag for an exact published version.
