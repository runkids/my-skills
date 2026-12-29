#!/usr/bin/env bash
# Write the ranking of all open opportunities into .feature-radar/base.md.
# Run from the project root. The opportunity files are the source; the table
# in base.md is generated and must not be edited by hand.
#
#   ranking.sh          update the table, adding the section if it is missing
#   ranking.sh --check  exit 0 if the table is current, 1 if it is out of date,
#                       2 if base.md has no ranking section
set -euo pipefail

BASE=".feature-radar/base.md"
START='<!-- ranking:start -->'
END='<!-- ranking:end -->'

[ -f "$BASE" ] || { echo "ranking.sh: $BASE not found" >&2; exit 3; }

rows() {
  local f
  for f in .feature-radar/opportunities/*.md; do
    [ -f "$f" ] || continue
    awk -v file="opportunities/$(basename "$f")" '
      function value(key) {
        key = "**" key "**:"
        if (index($0, key) != 1) return ""
        $0 = substr($0, length(key) + 1)
        gsub(/^[[:space:]]+|[[:space:]]+$/, "")
        return $0
      }
      /^## / { exit }
      title == "" && /^# / {
        title = $0
        sub(/^# +/, "", title); sub(/^[0-9]+\. */, "", title); sub(/[[:space:]]+$/, "", title)
        gsub(/\|/, "\\|", title)
        next
      }
      /^\*\*Status\*\*:/      { status = value("Status") }
      /^\*\*Implemented\*\*:/ { if (value("Implemented") != "") finished = 1 }
      /^\*\*Impact\*\*:/      { impact = value("Impact") }
      /^\*\*Effort\*\*:/      { effort = value("Effort") }
      /^\*\*Tier\*\*:/        { tier = value("Tier") }
      /^\*\*Evaluated\*\*:/   { evaluated = value("Evaluated") }
      END {
        order = 5
        if (tier == "Build next") order = 1
        if (tier == "Build soon") order = 2
        if (tier == "Monitor") order = 3
        if (tier == "Skip") order = 4
        if (tier == "") tier = "Not evaluated"
        if (evaluated == "") evaluated = "—"
        if (finished) status = "Awaiting confirmation"
        number = file
        sub(/^opportunities\//, "", number); sub(/-.*/, "", number)
        printf "%d\t%s\t| %s | %s | [%s](%s) | %s | %s | %s | %s |\n",
          order, number, tier, number, title, file, status, impact, effort, evaluated
      }
    ' "$f"
  done | sort -t "$(printf '\t')" -k1,1n -k2,2 | cut -f3-
}

block() {
  echo "$START"
  echo "| Tier | # | Opportunity | Status | Impact | Effort | Evaluated |"
  echo "|------|---|-------------|--------|--------|--------|-----------|"
  rows
  echo "$END"
}

starts=$(grep -cxF -- "$START" "$BASE" || true)
ends=$(grep -cxF -- "$END" "$BASE" || true)
if [ "$starts" = 0 ] && [ "$ends" = 0 ]; then
  has_section=false
elif [ "$starts" = 1 ] && [ "$ends" = 1 ] \
  && [ "$(grep -nxF -- "$START" "$BASE" | cut -d: -f1)" -lt "$(grep -nxF -- "$END" "$BASE" | cut -d: -f1)" ]; then
  has_section=true
else
  echo "ranking.sh: $BASE needs exactly one '$START' followed by one '$END'" >&2
  exit 3
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
block > "$tmp/block"

if [ "${1:-}" = "--check" ]; then
  [ "$has_section" = true ] || exit 2
  awk -v s="$START" -v e="$END" '$0 == s { on = 1 } on { print } $0 == e { on = 0 }' "$BASE" > "$tmp/current"
  cmp -s "$tmp/block" "$tmp/current" || exit 1
  exit 0
fi

if [ "$has_section" = true ]; then
  awk -v s="$START" -v e="$END" -v block="$tmp/block" '
    $0 == s { while ((getline line < block) > 0) print line; skip = 1 }
    !skip { print }
    $0 == e { skip = 0 }
  ' "$BASE" > "$tmp/base"
else
  # New section: after Tracking Summary, or at the end if there is none
  awk -v block="$tmp/block" '
    function section() {
      print "## Ranking"
      print ""
      while ((getline line < block) > 0) print line
      done = 1
    }
    /^## / && summary && !done { section(); print "" }
    /^## Tracking Summary[[:space:]]*$/ { summary = 1 }
    { print }
    END { if (!done) { print ""; section() } }
  ' "$BASE" > "$tmp/base"
fi

if cmp -s "$tmp/base" "$BASE"; then
  echo "Ranking is current"
else
  cat "$tmp/base" > "$BASE"
  echo "Updated the ranking in $BASE"
fi
