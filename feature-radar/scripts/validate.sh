#!/usr/bin/env bash
# Feature Radar Validation Script
# Run from the project root. Validates .feature-radar/ against SPEC.md and,
# in repositories with a skills/ directory, SKILL.md frontmatter.
# Exit 0 = pass, Exit 1 = errors found
set -euo pipefail

RED='\033[0;31m'
YLW='\033[0;33m'
GRN='\033[0;32m'
RST='\033[0m'

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)

errors=0
warnings=0

error() { echo -e "  ${RED}ERROR${RST}: $1"; errors=$((errors + 1)); }
warn()  { echo -e "  ${YLW}WARN${RST}:  $1"; warnings=$((warnings + 1)); }
pass()  { echo -e "  ${GRN}OK${RST}:    $1"; }

# Print the value of the first "**Key**: value" line. Status 1 if there is none.
field_value() {
  awk -v key="**$2**:" '
    index($0, key) == 1 {
      value = substr($0, length(key) + 1)
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
      print value
      found = 1
      exit
    }
    END { exit !found }
  ' "$1"
}

# check_field FILE KEY "|Allowed|Values|"
check_field() {
  local value
  if ! value=$(field_value "$1" "$2"); then
    error "missing **$2**: field"
  elif [ -z "$value" ]; then
    error "**$2**: is empty"
  else
    case "$3" in
      *"|$value|"*) ;;
      *) error "**$2**: '$value' is not one of: $(echo "${3//|/ | }" | sed 's/^ | //; s/ | $//')" ;;
    esac
  fi
}

# check_date FILE KEY — optional field, must be YYYY-MM-DD when present
check_date() {
  local value
  value=$(field_value "$1" "$2") || return 0
  if ! grep -qE '^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$' <<< "$value"; then
    error "**$2**: '$value' is not a YYYY-MM-DD date"
  fi
}

# check_tier FILE — Tier is optional, but must be dated and match the newest evaluation
check_tier() {
  local tier newest
  newest=$(awk '
    /^## / { inside = ($0 ~ /^## Evaluations[[:space:]]*$/); next }
    inside && /^### / { sub(/^### [0-9-]+ — /, ""); sub(/[[:space:]]+$/, ""); print; exit }
  ' "$1")
  if ! tier=$(field_value "$1" Tier); then
    [ -z "$newest" ] || warn "has evaluations but no **Tier**: field"
    return 0
  fi
  check_field "$1" Tier "|Build next|Build soon|Monitor|Skip|"
  field_value "$1" Evaluated > /dev/null || warn "**Tier**: has no **Evaluated**: date"
  if [ -z "$newest" ]; then
    warn "**Tier**: has no entry under '## Evaluations'"
  elif [ "$newest" != "$tier" ]; then
    warn "**Tier**: is '$tier' but the newest evaluation says '$newest'"
  fi
}

# ─── Layer 1: SKILL.md Frontmatter ──────────────────────────────────────────

if [ -d skills ]; then
  echo ""
  echo "=== Layer 1: SKILL.md Frontmatter ==="
  echo ""
fi

for skill_file in skills/*/SKILL.md; do
  [ -f "$skill_file" ] || continue
  skill_dir=$(basename "$(dirname "$skill_file")")
  echo "[$skill_dir]"

  # Check name field (frontmatter is between the first pair of ---)
  name=$(awk '
    /^---$/ { n++; next }
    n == 1 && /^name:/ { sub(/^name:[[:space:]]*/, ""); print; exit }
  ' "$skill_file")
  if [ -z "$name" ]; then
    error "missing 'name' field"
  elif ! grep -qE '^[a-z0-9]+(-[a-z0-9]+)*$' <<< "$name"; then
    error "name '$name' is not kebab-case"
  elif [ "${#name}" -gt 64 ]; then
    error "name is ${#name} chars (max 64)"
  elif [ "$name" != "$skill_dir" ]; then
    error "name '$name' does not match directory '$skill_dir'"
  else
    pass "name: $name"
  fi

  # Extract description (handles multi-line | syntax)
  desc=$(awk '
    /^---$/ { n++; next }
    n != 1 { next }
    /^description:/ {
      # Check for inline value vs block scalar
      sub(/^description:[[:space:]]*/, "")
      if ($0 == "|" || $0 == ">") { capture = 1; next }
      if ($0 != "") { print; next }
      capture = 1; next
    }
    capture && /^[a-z]/ { capture = 0 }
    capture && /^[[:space:]]/ { sub(/^[[:space:]]+/, ""); print }
  ' "$skill_file")

  if [ -z "$desc" ]; then
    error "missing 'description' field"
  else
    desc_len=${#desc}
    if [ "$desc_len" -gt 1024 ]; then
      error "description is ${desc_len} chars (max 1024)"
    else
      pass "description: ${desc_len} chars"
    fi

    # Warning: description should contain "Use when" or "Trigger phrases"
    if ! grep -qiE 'Use when|Trigger phrases' <<< "$desc"; then
      warn "description lacks 'Use when' or 'Trigger phrases'"
    fi
  fi

  # Warning: body length (lines after frontmatter closing ---)
  body_lines=$(awk '/^---$/{n++; next} n>=2' "$skill_file" | wc -l | tr -d ' ')
  if [ "$body_lines" -gt 500 ]; then
    warn "body is ${body_lines} lines (recommended max 500)"
  fi

  echo ""
done

# ─── Layer 2: SPEC.md Compliance (.feature-radar/) ──────────────────────────

if [ -d ".feature-radar" ]; then
  echo "=== Layer 2: .feature-radar/ SPEC Compliance ==="
  echo ""

  echo "[structure]"
  for dir in archive opportunities specs references; do
    [ -d ".feature-radar/$dir" ] || error "missing directory ${dir}/"
  done
  [ -f ".feature-radar/base.md" ] || error "missing base.md"
  echo ""

  # archive/ and opportunities/: filename format and required fields
  numbers=""
  for dir in archive opportunities; do
    for f in ".feature-radar/$dir"/*.md; do
      [ -f "$f" ] || continue
      fname=$(basename "$f")
      echo "[$dir/$fname]"

      if ! grep -qE '^[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*\.md$' <<< "$fname"; then
        error "filename '$fname' does not match {nn}-{slug}.md format"
      else
        pass "filename format OK"
        numbers="${numbers}${fname%%-*}"$'\n'
      fi

      if [ "$dir" = "archive" ]; then
        check_field "$f" Status "|Done|Covered|Rejected|N/A|Deferred|"
        check_date "$f" Archived
        if [ "$(field_value "$f" Status || true)" = "Deferred" ] \
          && [ -z "$(field_value "$f" "Revisit when" || true)" ]; then
          warn "Deferred item has no **Revisit when**: condition"
        fi
      else
        check_field "$f" Status "|Open|Partially Done|Low Priority|"
        check_field "$f" Impact "|High|Medium|Low|"
        check_field "$f" Effort "|Low|Medium|High|"
        check_date "$f" Evaluated
        check_tier "$f"
      fi
      check_date "$f" Created
      echo ""
    done
  done

  # Numbers are shared across archive/ and opportunities/
  duplicates=$(printf '%s' "$numbers" | sort | uniq -d)
  if [ -n "$duplicates" ]; then
    echo "[numbering]"
    for nn in $duplicates; do
      error "number ${nn} is used more than once across archive/ and opportunities/"
    done
    echo ""
  fi

  # specs/ and references/: topic filenames and classification
  for dir in specs references; do
    for f in ".feature-radar/$dir"/*.md; do
      [ -f "$f" ] || continue
      fname=$(basename "$f")
      echo "[$dir/$fname]"
      if ! grep -qE '^[a-z0-9]+(-[a-z0-9]+)*\.md$' <<< "$fname"; then
        warn "filename '$fname' is not kebab-case"
      else
        pass "filename format OK"
      fi
      # ecosystem-trends.md is a running log, not a classified learning
      if [ "$dir" = "specs" ] && [ "$fname" != "ecosystem-trends.md" ] \
        && ! grep -qE '^## (Pattern|Decision|Pitfall|Technique)[[:space:]]*$' "$f"; then
        warn "no '## Pattern', '## Decision', '## Pitfall' or '## Technique' section"
      fi
      echo ""
    done
  done

  # Warning: base.md Tracking Summary count reconciliation
  if [ -f ".feature-radar/base.md" ]; then
    echo "[base.md count reconciliation]"
    for dir in archive opportunities specs references; do
      dirpath=".feature-radar/$dir"
      if [ -d "$dirpath" ]; then
        actual=$(find "$dirpath" -name '*.md' -type f | wc -l | tr -d ' ')
      else
        actual=0
      fi

      # Extract count from base.md tracking table
      # Format: | archive/ | {n} | ...
      reported=$(awk -F'|' -v dir="${dir}/" '
        /^\|/ {
          category = $2
          gsub(/[[:space:]`]/, "", category)
          if (category == dir) { gsub(/[[:space:]]/, "", $3); print $3; exit }
        }
      ' ".feature-radar/base.md")

      if [ -z "$reported" ]; then
        warn "${dir}/ has no count in the base.md Tracking Summary"
      elif [ "$reported" != "$actual" ]; then
        warn "${dir}/ count mismatch: base.md says ${reported}, actual ${actual}"
      else
        pass "${dir}/ count: ${actual}"
      fi
    done
    echo ""

    # The ranking table is optional, but must match the opportunity files
    ranking=0
    message=$(bash "$SCRIPT_DIR/ranking.sh" --check 2>&1) || ranking=$?
    case "$ranking" in
      0) echo "[base.md ranking]"; pass "ranking is current"; echo "" ;;
      1) echo "[base.md ranking]"; warn "ranking does not match opportunities/: run ranking.sh"; echo "" ;;
      2) ;;
      *) echo "[base.md ranking]"; error "$message"; echo "" ;;
    esac
  fi
else
  echo ""
  echo "=== Layer 2: Skipped (.feature-radar/ not found) ==="
  echo ""
fi

# ─── Summary ────────────────────────────────────────────────────────────────

echo "─────────────────────────────────────"
if [ "$errors" -gt 0 ]; then
  echo -e "${RED}FAILED${RST}: ${errors} error(s), ${warnings} warning(s)"
  exit 1
elif [ "$warnings" -gt 0 ]; then
  echo -e "${YLW}PASSED${RST}: 0 errors, ${warnings} warning(s)"
  exit 0
else
  echo -e "${GRN}PASSED${RST}: all checks passed"
  exit 0
fi
