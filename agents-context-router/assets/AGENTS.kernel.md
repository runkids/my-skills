# AGENTS.md — <project>

<One paragraph: what this repo is and its stack.> This file holds only the rules every task needs. Task details are loaded per topic, so the whole wiki never lands in one context.

## Language

- Instruction files (this file, skills, wiki topic pages), code, identifiers, comments and commits: <English>.
- Reply to the user in <language>.
- Human docs (`README.md`, `wiki/history/`): <language>. Keep new milestone logs in the same language.

## Always Applies

- **<Rule name>.** <A behaviour every task needs, with the one-line trigger for the topic that has the procedure, e.g. "If every run fails the same way, suspect our code first; load `debugging`.">
- **Keep the docs true.** Verify descriptive claims against code and tests, then fix stale docs. A conflict with a hard limit, safety rule or intended requirement is not permission to weaken that rule: surface the conflict and resolve it with the owner. When your change alters behaviour that a topic describes, update its original source in the same change. Keep task-specific lessons in their topic; promote a one-line rule to the kernel only when every task needs it. Put finished milestones in the project archive and add them to the history index. Run `python3 scripts/ai-context.py check` after any doc change. The procedure is in the `ai-context` topic.
- **Search before you edit, and change as little as possible.** Match the existing style.
- **Helper files go in the repo.** Put helper scripts in `scripts/<area>/` and their state in `data/<area>/`. Never write them anywhere else.

## Hard Limits

- <Things that must never happen: secrets, destructive commands, outputs outside allowed paths, ports, and so on.>

## Load Context Per Task

Run these commands from the project root. From a subdirectory, use the path to the same script (e.g. `python3 ../scripts/ai-context.py list` from `wiki/`).

```sh
python3 scripts/ai-context.py list      # topics and when to pick them
python3 scripts/ai-context.py --find <text>  # locate an error code or symbol in routed sections
python3 scripts/ai-context.py <topic>   # print only that topic's sections
python3 scripts/ai-context.py check     # validate paths, headings and byte budgets
```

| Topic | Use when |
|---|---|
| `<topic>` | <one line> |
| `ai-context` | Adding, moving or splitting docs and topics; `check` failures |

Load a clear table match directly. Use `list` to discover topics. Load a second topic only when the task spans both.

If the shared rules suffice, skip topic loading. For missing or conflicting details, inspect the relevant source, code or tests. Use the configured history index (default `wiki/README.md`).

Before moving sections or changing routes, load `ai-context` and save the affected topic outputs for comparison. For a new topic, map existing files or sections in `wiki/ai-context.json`. Create a page in `wiki/` only for new material. Add a row above and run `check`.

If a topic goes over budget, split it rather than raising the cap. Skills are workflow adapters that load topics. They are not the source of truth.

## Verification

```sh
<build/test/lint commands>
python3 scripts/ai-context.py check    # doc/topic changes
```
