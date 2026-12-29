# Route an existing OKF bundle

Keep an existing [Open Knowledge Format](https://github.com/open-knowledge-format/open-knowledge-format/blob/527e81af/SPEC.md)
bundle where it is. This example uses `docs/` for the bundle. If you only
need one procedure from a larger documentation site, keep the default
`wiki/` and copy just the topic mapping below into your config.

To restore a backup, the agent needs only `## Steps` from
`docs/2026-01-12-restore.md`. Keep the dated filename and the generated
indexes. Use the directory indexes to find candidate pages, then check their
descriptions and headings. If an index is missing, start from page headers.

List `restore` in backticks in the root `AGENTS.md` with a trigger such as
“Load `restore` to recover a backup.” This example uses the default config
path, `wiki/ai-context.json`. For an existing router, keep its wiki and
router paths and merge the relevant routes and exceptions. Coverage of
ordinary Markdown pages applies only inside the configured wiki directory.

```json
{
  "wikiDir": "docs",
  "routerFile": "AGENTS.md",
  "unrouted": {
    "docs/index.md": "Bundle index",
    "docs/log.md": "Bundle change log",
    "docs/*/index.md": "Directory indexes",
    "docs/*/log.md": "Directory change logs"
  },
  "topics": {
    "restore": {
      "sources": [{"path": "docs/2026-01-12-restore.md", "heading": "Steps", "frontmatter": true}]
    }
  }
}
```

`frontmatter` skips heading-like comments in the page metadata.
The two wildcard patterns also match deeper directories. Keep the exceptions
specific to the reserved filenames so `check` still catches an unrouted
`docs/storage/new.md`.

For a bundle in `wiki/`, omit `wikiDir` and replace the `docs/` prefix in the
sources and exceptions with `wiki/`. For a bundle at the project root,
use `"wikiDir": "."` and remove the `docs/` prefix from the paths and patterns.
This also brings Markdown in `.github/` and `node_modules/` into scope.
`skipDirs` only applies outside the wiki.

By default, `check` treats `history/` under the wiki as an archive. Even if a
topic loads `docs/history/backup.md`, list its path in the configured
`routerFile` (`AGENTS.md` here). If these are ordinary pages, set `historyDir`
to the project-relative path of your actual archive.

```sh
python3 scripts/ai-context.py list
python3 scripts/ai-context.py restore
python3 scripts/ai-context.py check
```

Confirm that `list` picks up the first page's one-line `description` or set
one on the topic. Verify that `restore` includes all recovery steps and ends
before the next peer heading. Run a separate link check for the indexes.
