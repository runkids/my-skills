# Validate Files

Check `.feature-radar/` against `references/SPEC.md`, then fix what can be fixed safely. In a repository that has a `skills/` directory, the script also checks SKILL.md frontmatter.

## Step 1: Run the script

Run it from the root of the user's project. `{skill-dir}` is the directory that contains the feature-radar SKILL.md:

```bash
bash "{skill-dir}/scripts/validate.sh"
```

- **Exit 0**: no errors (there may be warnings)
- **Exit 1**: errors found

## Step 2: Report

```
── Feature Radar: Validate ──

Errors:   {n}
Warnings: {n}

{each error/warning with file path and issue}
```

If everything passes, say so and stop. When validation is the last step of another workflow, report only problems.

## Step 3: Fix

| Issue | Fix |
|-------|-----|
| Filename not `{nn}-{slug}.md` | Rename the file |
| Duplicate number | Ask the user which item keeps it; give the other the next free number |
| Missing or empty `**Status**` / `**Impact**` / `**Effort**` | Propose a value from the content, ask the user to confirm |
| Value not allowed by SPEC.md | Map it to the closest allowed value; ask if the meaning would change |
| Invalid date | Correct it to `YYYY-MM-DD`; if the date is unknown, remove the line |
| `**Tier**` without `**Evaluated**`, or not matching the newest evaluation | Take both from the newest `## Evaluations` entry; if there is none, remove `**Tier**` |
| `Deferred` without `**Revisit when**` | Propose a condition from the content, ask the user to confirm |
| Missing directory | Create it |
| Missing `base.md` | Generate it per Bootstrap in SKILL.md |
| Missing or wrong count in `base.md` | Add the row or correct the number |
| Ranking does not match `opportunities/` | Run `scripts/ranking.sh` |
| Broken ranking markers in `base.md` | Remove the leftover markers and table, then run `scripts/ranking.sh` |
| `specs/` or `references/` filename not kebab-case | Rename the file and update links to it |
| `specs/` file without a classification heading | Add the heading that fits: Pattern, Decision, Pitfall, or Technique |
| `description` > 1024 chars | Cut the least essential trigger examples, keep what it does and "Use when" |
| `description` lacks "Use when" | Add it based on the skill's purpose |
| `name` missing or not matching its directory | Set it to the directory name; ask before renaming a directory |
| `name` not kebab-case or > 64 chars | Propose a new name and ask, because the name is how the skill is invoked |
| Skill body > 500 lines | Report it; what to extract is the user's call |

Run the script again to confirm the errors are resolved. List anything that still needs the user.
