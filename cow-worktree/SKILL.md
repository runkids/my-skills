---
name: cow-worktree
description: Prepare, reuse, verify and safely retire isolated Git worktrees for parallel coding agents. Use when assigning branches, reducing repeated dependency installs, checking macOS APFS copy-on-write cache reuse, or investigating worktree disk costs. Use native Git and standard package caches on other filesystems.
---

# Parallel worktrees with bounded cache reuse

Git 2.31+ and Bash 3.2+ for the helper. Optional verified cache cloning uses macOS APFS and Python 3.9+ standard library. No third-party packages.

Follow the user's checkout, branch, runtime, test and cleanup boundaries. This skill grants no permission to commit, push, merge, install tools, run untrusted package scripts or delete another agent's files.

## 1. Assign one writer

Resolve this skill's own directory from the loaded SKILL.md, including when Skillshare linked it. Set `WT` to the absolute path of [scripts/worktree.sh](scripts/worktree.sh). Run the helper with Bash. Never source it. Keep [scripts/cache.py](scripts/cache.py) beside it.

1. Read applicable project instructions. From the checkout run `bash "$WT" inspect`. Check branch ownership with the coordinator. Record agent, path, branch, starting SHA, intended integration ref and runtime. Allocate separate ports, test homes, database names and build directories.
2. When already in the assigned linked worktree, use it as is. Inspect detached HEAD or an unexpected branch with the coordinator. Do not nest another checkout, switch branches or claim someone else's worktree. A linked worktree is identified by different physical Git directory and common directory paths. A .git file alone is insufficient.
3. From the primary checkout, choose a **new** branch, an absent sibling path under an existing directory outside any checkout, and an explicit trusted base. Example for a coordinator who has already verified main:

```bash
SOURCE=$(git rev-parse --show-toplevel)
TASK="$(dirname "$SOURCE")/worker-docs-42"
BRANCH=agents/docs-42
BASE=$(git rev-parse --verify 'refs/heads/main^{commit}')
bash "$WT" create "$BRANCH" "$TASK" "$BASE"
cd "$TASK"
```

The helper uses `git worktree add -b`. It refuses existing destinations. Repeating the command **inside** the matching assigned worktree returns REUSE. On a partial failure inspect Git's list, paths and refs before retrying. Never overwrite, reset, clean or stash the donor. Never copy its checkout or Git metadata. A dirty donor may supply a committed base, never a cache.

Git shares the object database and most refs/configuration. Each checkout has a separate index and working files. Ordinary checkout materializes tracked files without any CoW guarantee. Uncommitted edits do not transfer. A linked checkout is not a security sandbox. Use only trusted repositories and hooks.

## 2. Decide whether to seed an ignored directory

Default to native package caches. Seed only when **all** of the following hold.

- An existing, trusted, successful frozen install or build is available, its writer is idle and the output is reproducible. No active installs, watchers, concurrent writers, running databases or untrusted artifacts. Do not scan a private directory looking for candidates.
- The donor and recipient use the same committed revision, tracked lockfiles, manifests, workspace/patch inputs, exact tool versions, OS, architecture, ABI, build flags, install options and execution paths. Verify these in each project's approved runtime. Compare relevant environment and tool configuration without printing secrets. A matching lockfile alone does not establish how dependencies were built.
- The directory is dedicated to dependencies or disposable build outputs. Check for embedded paths, wrapper scripts, native addons, local packages, credentials, private registries, secrets, extra volumes, database files and user edits. Skip if uncertain. Never transfer .git, dotenv files, authentication settings, application data, VM images, container volumes or broad home caches. Never symlink a writable tree across agents. Do not use a hard-link farm.
- The donor and recipient must be on the **same APFS volume**. Skip cross-volume seeding even if both volumes are APFS. A macOS host does not establish this inside a container. Do not transfer macOS binaries to Linux. Honor container-only policies.

### Optional verified fast path

Use this only for the listed kinds. Examples of profile syntax are `node@22.14.0+abi127+pnpm@9.15.0+arm64+dev` and `go@1.26.1+darwin+arm64+cgo0+trimpath`. Pass a project subdirectory relative to the Git root, or a dot for the root. No runtime tools are executed to guess provenance. Build a non-secret profile from **verified** versions and install settings. Include Node, ABI, manager and architecture for JS, or Go version, target, CGO and flags for Go. Only attest after a known successful build. Do not seal an arbitrary old directory to make it eligible.

```bash
# Example values only. Confirm each side independently.
BUILT_WITH=node@22.14.0+abi127+npm@10.9.2+arm64+dev
NEEDED=node@22.14.0+abi127+npm@10.9.2+arm64+dev
# Execute only if the donor is idle and its provenance is known.
cd "$SOURCE" || exit 1
SEAL=$(bash "$WT" seal npm . "$BUILT_WITH") || exit 2
cd "$TASK" || exit 1
bash "$WT" seed npm . "$NEEDED" "$SOURCE" "$SEAL"
```

Keep the seal with the build record outside the checkout. It fingerprints versions supplied by the agent, host release/architecture, manifests, lockfile, relative paths, modes and contents. It cannot authenticate an unknown build or detect every secret or encoded path. Never invent version strings. A seal may be reused only while its inputs remain unchanged.

The helper rejects linked roots, tracked or non-ignored candidates, unsafe links, common local paths and private files. It limits regular files to 128 MiB each and 4 GiB total. It checks both mounts and device IDs. A successful [macOS `cp -cR`](https://github.com/apple-oss-distributions/file_cmds/blob/main/cp/cp.1#L135-L143) can silently fall back to copying, so it runs only on a 64 KiB probe. Sharing is verified via APFS clone IDs and independent inodes. Each payload file uses native clonefile with no byte-copy fallback. Only relative links resolving inside the cache are reconstructed. A private staging directory is rechecked and published with exclusive rename. Failure leaves an existing destination alone.

On FALLBACK (exit 2), inspect the reason. For an existing destination, verify ownership and contents before any action. Never run a destructive reinstall over it. For an absent destination, use the normal setup below. On STOP or a Git error, resolve ownership, conflicts or repository state first. Never retry with recursive copying.

## 3. Select setup by stack

Use project scripts and pinned versions. On a monorepo, use the owning workspace root and its lockfile. Verify local package paths resolve inside this worktree. Do not regenerate locks. Require approval for network access or lifecycle scripts where the project requires it.

| Stack | Reuse decision | Standard path in the assigned checkout |
|---|---|---|
| pnpm | Kind `pnpm` for ignored node_modules with package.json and pnpm-lock.yaml. Skip workspace links outside the candidate, absolute virtual store paths and incompatible native packages. | Use the existing pnpm store with `pnpm install --frozen-lockfile --prefer-offline`. Prefer the store for workspaces. |
| npm | Kind `npm` for ignored node_modules with package.json and package-lock.json. Skip local file dependencies and builds tied to the donor. | Use `npm ci --prefer-offline` only with a new empty destination. It removes existing node_modules. |
| Go | Prefer Go's managed module and build caches. Kind `go` applies only to an existing dedicated ignored .go-build with go.mod and go.sum, built for relocation. Never clone a shared GOCACHE volume. | Use `go mod download` when needed. For an isolated build cache set GOCACHE to the absolute task-local .go-build path in the build runtime. Respect go.work and replace directives. |
| Rust | Reuse Cargo's managed registry and Git download cache. Keep Cargo credentials local. Build scripts, incremental state and dep-info can embed absolute paths. Skip copying target. | Give each writer its own CARGO_TARGET_DIR. Use `cargo fetch --locked` and `cargo build --locked` with the pinned toolchain, target and features. |
| Python | Reuse the package manager's wheel/download cache. Check Python version, ABI, platform and the project's lock. Virtual environments have absolute shebangs and interpreter links. | Create a fresh environment using the project manager, such as `uv sync --frozen`, or `python3 -m venv .venv` then install the project's locked requirements with its interpreter. Never copy .venv or site-packages. |

If no lock exists, follow the project's approved setup without seeding. After setup, run the smallest relevant import/build/test, verify tool and link paths, then check Git status in both checkouts. Leave unexpected edits intact and report them.

## 4. Measure and retire

Record `df -Pk` on the actual volume before checkout, after checkout, after seeding and after cleanup. Subtract available KiB after from before for net usage. Keep other writes quiet. Compare against a separate disposable baseline for savings claims. Directory totals from du can count shared extents repeatedly. Snapshots, background writers, compression and delayed reclamation affect df. CoW writes diverge over time. Monitor shared caches separately and never prune them during worktree cleanup.

For each successful seed, compare `logical_bytes` with `df_used_delta_kib` (available KiB before minus after). Check the clone IDs and write isolation separately. Verify space savings against a fresh write on the same volume. If the baseline is flat, the delta is negative, or the result is noisy or comparable to the baseline, report savings as **inconclusive** and skip further seeding until verified. Never extrapolate these figures to tracked files.

### Mandatory cleanup gate

Only the coordinator retires an assigned checkout with cleanup authorization. Verify the agent has finished, no processes use the path, the reviewed final SHA is saved, and the intended integration branch is current and contains the change. Check handoff evidence, Git worktree list, branch and path. Check for stashes, local-only files, in-progress operations, submodules and hidden index flags. Stop on doubt. Never infer completion from inactivity.

[Git worktree removal](https://github.com/git/git/blob/master/builtin/worktree.c#L1280-L1315) can delete ignored files even with a clean `git status`. Before removal:

1. **Inventory every ignored file** from the task root. Run `(cd "$TASK" && bash "$WT" inventory)`. Inspect every escaped path locally, including entries under ignored directories and repository or global excludes. Do not publish private paths or file contents. If the scan fails, is incomplete, or shows an opaque directory, stop.
2. **Stop and keep the worktree** on any dotenv file, SQLite database or sidecar, note, unknown file, unexpected link, mount or other local data. This applies even inside `node_modules` or a build cache. Tell the owner what needs review. Never automatically delete, relocate or stash these items to pass the check.
3. **Only confirmed rebuildable caches are disposable.** Verify every entry against a known install or build and its reproducible inputs. Directory names and ignore rules never establish ownership. With explicit cleanup authorization only, move a verified cache to a new private same-volume holding path outside all checkouts. Never use `git clean`, recursive deletion or forced removal to clear the gate.
4. Stop all writers. Repeat inventory and require zero ignored entries, then check Git status and handoff again. The helper repeats inventory before removal and refuses even known caches. Checks cannot prevent another process writing after inspection.

Run the removal command from a **different** checkout of the same repository. Use the full SHA from the approved handoff, never a value discovered and automatically accepted during cleanup. Pass the actual trusted integration ref, never the task branch, an alias or an arbitrary descendant.

```bash
bash "$WT" remove "$TASK" "$BRANCH" "$APPROVED_SHA" refs/heads/main --agent-done
```

The helper refuses dirty, ignored, untracked, locked, mismatched or unmerged checkouts. Keep squash/rebase merges without ancestry for manual verification. Never delete a branch or prune registrations. Successful removal retains the branch. Verify the worktree list, free space and surviving checkout, then report what was retained.

## 5. Run safety regressions

From the skill directory run `python3 -I -B tests/test_worktree.py` with Python 3.9+ and Git. [The tests](tests/test_worktree.py) create disposable repositories under the system temporary directory. They exercise ignored data hidden by clean status, unknown files inside caches, dirty and unmerged refusals, safe removal and branch retention. They simulate a volume mismatch without touching external disks. On macOS APFS they compare a 16 MiB fresh write with a verified clone and modify only the clone. On Linux they check fallback without creating the cache. Never use a live checkout as a deletion fixture.
