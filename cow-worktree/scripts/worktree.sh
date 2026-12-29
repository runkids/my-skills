#!/bin/bash
# Bash 3.2+, Git. Run from the repository that owns the task.
set -euo pipefail
unset CDPATH
die() { printf 'STOP: %s\n' "$*" >&2; exit 1; }
physical() { (cd -P -- "$1" && pwd -P); }
exists() { [[ -e "$1" || -L "$1" ]]; }
measure() { LC_ALL=C df -Pk "$1"; }
available_kib() {
  local snapshot
  snapshot=$(measure "$1") || return 1
  printf '%s\n' "$snapshot" >&2
  printf '%s\n' "$snapshot" | awk 'NR == 2 && $4 ~ /^[0-9]+$/ { print $4; ok=1 } END { if (!ok) exit 1 }'
}
# Git may warn about an unreadable directory and still return success.
# Stream filenames on fd 3 and capture only diagnostics.
ignored_paths() {
  local warnings
  warnings=$(git -c core.fsmonitor=false -c core.untrackedCache=false ls-files --others --ignored --exclude-standard -z 2>&1 >&3) || die 'ignored inventory failed'
  [[ -z $warnings ]] || die 'incomplete ignored inventory; check Git warnings and permissions'
}
# Do not collapse an ignored directory into a single status entry. Stream
# NUL-delimited names and escape control characters without reading contents.
inventory() {
  ignored_paths 3>&1 |
    (
      count=0
      while IFS= read -r -d '' path; do
        printf 'IGNORED %q\n' "$path"
        count=$((count + 1))
      done
      printf 'ignored_entries=%s\n' "$count"
      if [[ $1 == block && $count != 0 ]]; then
        die 'ignored entries present; retain checkout and review each path'
      fi
    )
}
for var in GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_NAMESPACE; do
  [[ -z ${!var-} ]] || die "unset $var before worktree operations"
done
export GIT_OPTIONAL_LOCKS=0
here=$(physical "$(dirname "$0")")
root=$(physical "$(git rev-parse --show-toplevel)") || die 'run inside a Git checkout'
cd "$root"
common=$(physical "$(git rev-parse --git-common-dir)")
admin=$(physical "$(git rev-parse --absolute-git-dir)")
branch=$(git symbolic-ref -q --short HEAD || :)
case "$root" in *$'\n'*) die 'unsupported path' ;; esac

case ${1-} in
  inventory)
    inventory list ;;
  inspect)
    git worktree list --porcelain
    printf 'current=%s branch=%s linked=%s\n' "$root" "${branch:-detached}" "$([[ $admin != "$common" ]] && echo yes || echo no)"
    git status --porcelain=v1 --untracked-files=normal
    measure "$root" ;;
  create)
    [[ $# == 4 ]] || die 'create BRANCH ABSOLUTE_PATH BASE'
    git check-ref-format --branch "$2" >/dev/null
    [[ $2 != -* && $2 != @* && $3 == /* && $3 != */ && $3 != *$'\n'* ]] || die 'invalid branch or absolute path'
    parent=$(physical "$(dirname "$3")") || die 'parent must exist'
    dest=$parent/$(basename "$3")
    if [[ $admin != "$common" ]]; then
      [[ $branch == "$2" && $dest == "$root" ]] || die "already linked: $root ($branch); check assignment"
      printf 'REUSE %s\n' "$root"
      exit 0
    fi
    exists "$dest" && die 'destination already exists; inspect it before reuse'
    case "$dest/" in "$root/"*|"$common/"*) die 'use a sibling outside the source' ;; esac
    if git -C "$parent" rev-parse --git-dir >/dev/null 2>&1; then die 'destination inside another repository'; fi
    base=$(git rev-parse --verify --end-of-options "$4^{commit}") || die 'invalid base'
    measure "$parent"
    git worktree add -b "$2" -- "$dest" "$base"
    printf 'CREATED %s at %s\n' "$dest" "$base"
    measure "$dest" ;;
  seal|seed)
    fallback() { printf 'FALLBACK: %s. Use project-native setup; never bulk-copy.\n' "$*" >&2; exit 2; }
    [[ $(uname -s) == Darwin ]] || fallback 'non-macOS volume'
    command -v python3 >/dev/null || fallback 'Python 3 unavailable'
    helper() { python3 -I -B "$here/cache.py" "$@"; }
    [[ $1 == seal && $# == 4 || $1 == seed && $# == 6 ]] || die 'check seal/seed arguments'
    case $2 in
      npm) folder=node_modules; manifest=package.json; lock=package-lock.json ;;
      pnpm) folder=node_modules; manifest=package.json; lock=pnpm-lock.yaml ;;
      go) folder=.go-build; manifest=go.mod; lock=go.sum ;;
      *) die 'unknown stack' ;;
    esac
    [[ -n $3 && $3 != /* && /$3/ != */../* && $3 != *$'\n'* ]] || die 'invalid subdirectory'
    check_root() {
      local tree=$1 subdir=$2 untracked tracked
      [[ $(git -C "$tree" rev-parse --show-toplevel) == "$tree" ]] || fallback 'expected repo root'
      untracked=$(git -C "$tree" status --porcelain --untracked-files=normal) || fallback 'status failed'
      [[ -z $untracked ]] || fallback 'dirty checkout'
      git -C "$tree" --literal-pathspecs ls-files --error-unmatch -- "$subdir/$manifest" "$subdir/$lock" >/dev/null || fallback 'missing tracked inputs'
      tracked=$(git -C "$tree" --literal-pathspecs ls-files -- "$subdir/$folder") || fallback 'index unavailable'
      [[ -z $tracked ]] || fallback 'cache contains tracked files'
      git -C "$tree" check-ignore -q -- "./$subdir/$folder/" || fallback 'candidate is not ignored'
    }
    check_root "$root" "$3"
    if [[ $1 == seal ]]; then
      helper "$@" "$manifest" "$lock" "$folder"
      exit
    fi
    [[ $admin != "$common" && $5 == /* ]] || fallback 'seed only in a linked checkout with an absolute donor'
    donor=$(physical "$5") || fallback 'missing donor'
    [[ $donor != "$root" && $(git -C "$donor" rev-parse --path-format=absolute --git-common-dir) == "$common" ]] || fallback 'different repo or same checkout'
    check_root "$donor" "$3"
    head=$(git rev-parse --verify HEAD) || fallback 'missing HEAD'
    [[ $(git -C "$donor" rev-parse --verify HEAD) == "$head" ]] || fallback 'revision mismatch'
    helper mounts "$donor" "$3" "$folder"
    measure "$donor/$3/$folder"
    before=$(available_kib "$root/$3") || fallback 'cannot measure destination'
    # Bound cp's possible plain-copy fallback to one 64 KiB disposable file.
    probe=$(mktemp -d "$root/$3/.cow-probe.XXXXXXXX") || fallback 'probe unavailable'
    cleanup_probe() {
      local file
      for file in "$probe/source" "$probe/clone"; do
        if [[ -f $file && ! -L $file ]]; then rm -- "$file"; fi
      done
      rmdir "$probe"
    }
    trap cleanup_probe EXIT
    /usr/bin/head -c 65536 /dev/urandom > "$probe/source" || fallback 'probe write failed'
    /bin/cp -cR "$probe/source" "$probe/clone" || fallback 'probe refused'
    helper seed "$2" "$3" "$4" "$manifest" "$lock" "$folder" "$donor" "$6" "$probe"
    cleanup_probe
    trap - EXIT
    after=$(available_kib "$root/$3/$folder") || die 'seed published but disk usage unknown; inspect before retrying'
    printf 'df_available_before_kib=%s df_available_after_kib=%s df_used_delta_kib=%s\n' "$before" "$after" "$((before - after))" ;;
  remove)
    [[ $# == 6 && $6 == --agent-done ]] || die 'remove ABSOLUTE_PATH BRANCH EXPECTED_HEAD refs/heads/MAIN --agent-done'
    [[ $2 == /* && $2 != */ && $2 != *$'\n'* && -d $2 && ! -L $2 ]] || die 'expected an existing worktree path'
    dest=$(physical "$2")
    [[ $dest != "$root" && $root != "$dest/"* && -f "$dest/.git" && ! -L "$dest/.git" ]] || die 'not a separate linked checkout'
    cd "$dest"
    [[ $(physical "$(git rev-parse --show-toplevel)") == "$dest" && $(physical "$(git rev-parse --git-common-dir)") == "$common" ]] || die 'wrong repository'
    meta=$(physical "$(git rev-parse --absolute-git-dir)")
    [[ $meta == "$common/worktrees/"* && ! -e "$meta/locked" ]] || die 'primary, locked or unmanaged checkout'
    [[ $(git symbolic-ref --no-recurse -q HEAD) == "refs/heads/$3" && $(git rev-parse HEAD) == "$4" ]] || die 'branch or approved HEAD changed'
    case $5 in refs/heads/*|refs/remotes/*) ;; *) die 'provide a full integration branch ref' ;; esac
    [[ $5 != "refs/heads/$3" && $5 != "refs/remotes/"*"/$3" ]] || die 'cannot prove merge against task branch'
    git show-ref --verify --quiet "$5" || die 'integration ref unavailable'
    if git symbolic-ref -q "$5" >/dev/null; then die 'integration ref must not be an alias'; fi
    [[ ! -s $common/info/grafts ]] || die 'local ancestry overrides require review'
    git --no-replace-objects merge-base --is-ancestor "$4" "$5" || die 'not merged by ancestry; retain for manual review'
    for state in MERGE_HEAD REVERT_HEAD CHERRY_PICK_HEAD rebase-merge rebase-apply sequencer BISECT_LOG index.lock; do
      exists "$meta/$state" && die "operation in progress: $state"
    done
    inventory block >&2
    status=$(git status --porcelain=v1 --untracked-files=all --ignored=matching --ignore-submodules=none) || die 'status unavailable'
    [[ -z $status ]] || die 'dirty, untracked or ignored files present; retain checkout'
    flags=$(git ls-files -v | cut -c1 | sort -u) || die 'index unavailable'
    [[ -z $flags || $flags == H ]] || die 'hidden index flags or conflicts'
    cd "$root"
    measure "$dest"
    git worktree remove -- "$dest"
    measure "$(dirname "$dest")"
    printf 'REMOVED %s; branch retained\n' "$dest" ;;
  *) die 'use inspect, inventory, create, seal, seed or remove; see SKILL.md' ;;
esac
