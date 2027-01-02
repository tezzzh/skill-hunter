#!/bin/bash
# verify-docs.sh: verification for a docs / skill repository under tez-loop (verify_profile "docs").
# Copy to scripts/verify-docs.sh in the project, make it executable, and keep scripts/ in the
# project's default_forbidden_paths: the engine checks it out from base before running it.
#
#   ./scripts/verify-docs.sh [--fast]      (--fast is accepted and ignored: there is no slow part)
#
# Checks (each counts as one check in verify_result.json):
#   1. every Markdown file under DOCS_GLOBS is non-empty (not only whitespace)
#   2. every skill file (SKILL_GLOB, default */SKILL.md and .pi/skills/*/SKILL.md) starts with
#      YAML frontmatter that has non-empty `name:` and `description:`; `name` matches its folder
#   3. every file in REQUIRED_HEADINGS has each listed heading
#   4. every relative Markdown link [text](path) in those files points at a file or folder that
#      exists (http(s), mailto and pure #anchors are skipped; "#frag" after a path is stripped)
#
# Per-project settings: edit the block below, or set them in scripts/verify-docs.conf
# (sourced if present, same variable names).
#
# Output: artifacts/verify/verify_result.json
#   {"head","mode":"full","started_at","ended_at","exit_code","checks":{"expected","passed","failed"},
#    "failures":[{"check","file","detail"}]}
# Exit code: 0 when every check passed, 1 otherwise, 2 on bad usage. The engine judges by the
# report, not by the exit code; the report is always written, also on failure.
set -uo pipefail

# ---- settings (override in scripts/verify-docs.conf) -------------------------------------
DOCS_GLOBS=("*.md" "docs/**/*.md" "skills/**/*.md" ".pi/skills/**/*.md" "benchmarks/**/*.md")
SKILL_GLOBS=("skills/*/SKILL.md" ".pi/skills/*/SKILL.md")
# "path|Heading one|Heading two" — exact heading text after the #'s, any level
REQUIRED_HEADINGS=("README.md|")
EXCLUDE_DIRS=("node_modules" ".git" "artifacts")
# ------------------------------------------------------------------------------------------

ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT" || exit 2
[ -f scripts/verify-docs.conf ] && . scripts/verify-docs.conf
case "${1:-}" in ""|--fast) ;; -h|--help) sed -n 2,26p "$0"; exit 0 ;; *) echo "unknown argument: $1" >&2; exit 2 ;; esac

OUT=artifacts/verify; mkdir -p "$OUT"
STARTED="$(date -Iseconds)"; HEAD="$(git rev-parse --verify -q HEAD 2>/dev/null)" || HEAD="unknown"
PASSED=0; FAILED=0; FAILS="$(mktemp)"; trap 'rm -f "$FAILS"' EXIT

ok()   { PASSED=$((PASSED + 1)); }
bad()  { FAILED=$((FAILED + 1)); printf '%s\t%s\t%s\n' "$1" "$2" "$3" >> "$FAILS"; echo "  [FAIL] $1 $2: $3"; }

# files matching globs (bash 3.2: no globstar, so ** is expanded with find)
list_files() {
  local g ex=() d
  for d in "${EXCLUDE_DIRS[@]}"; do ex+=(-not -path "./$d/*" -not -path "*/$d/*"); done
  for g in "$@"; do
    case "$g" in
      *"**"*) local base="${g%%/\*\**}" name="${g##*/}"; [ -d "$base" ] && find "$base" -type f -name "$name" "${ex[@]}" ;;
      *) for f in $g; do [ -f "$f" ] && echo "$f"; done ;;
    esac
  done | sed 's|^\./||' | sort -u
}

echo "verify-docs: $ROOT @ ${HEAD:0:7}"
MD_FILES="$(list_files "${DOCS_GLOBS[@]}")"
SKILL_FILES="$(list_files "${SKILL_GLOBS[@]}")"

# 1. non-empty
while IFS= read -r f; do
  [ -n "$f" ] || continue
  if grep -q '[^[:space:]]' "$f"; then ok; else bad nonempty "$f" "file is empty"; fi
done <<< "$MD_FILES"

# 2. skill frontmatter
while IFS= read -r f; do
  [ -n "$f" ] || continue
  if [ "$(head -1 "$f")" != "---" ]; then bad frontmatter "$f" "must start with a --- frontmatter block"; continue; fi
  fm="$(awk 'NR==1{next} /^---$/{exit} {print}' "$f")"
  name="$(printf '%s\n' "$fm" | sed -n 's/^name:[[:space:]]*//p' | head -1 | tr -d '"'"'")"
  desc="$(printf '%s\n' "$fm" | sed -n 's/^description:[[:space:]]*//p' | head -1)"
  dir="$(basename "$(dirname "$f")")"
  if [ -z "$name" ]; then bad frontmatter "$f" "name: missing"
  elif [ -z "$desc" ] || [ "$desc" = '""' ]; then bad frontmatter "$f" "description: missing"
  elif [ "$name" != "$dir" ]; then bad frontmatter "$f" "name '$name' does not match folder '$dir'"
  else ok; fi
done <<< "$SKILL_FILES"

# 3. required headings
for spec in "${REQUIRED_HEADINGS[@]}"; do
  f="${spec%%|*}"; rest="${spec#*|}"
  [ -n "$f" ] || continue
  if [ ! -f "$f" ]; then bad heading "$f" "required file is missing"; continue; fi
  [ -n "$rest" ] || { ok; continue; }
  IFS='|' read -r -a hs <<< "$rest"
  for h in "${hs[@]}"; do
    [ -n "$h" ] || continue
    if grep -qE "^#{1,6}[[:space:]]+$(printf '%s' "$h" | sed 's/[][\.*^$/]/\\&/g')[[:space:]]*$" "$f"; then ok
    else bad heading "$f" "missing heading: $h"; fi
  done
done

# 4. relative links
while IFS= read -r f; do
  [ -n "$f" ] || continue
  d="$(dirname "$f")"; n=0; broken=""
  # [text](target) outside code spans; good enough for docs, not a full Markdown parser
  while IFS= read -r t; do
    t="${t%% *}"; t="${t%%\"*}"
    case "$t" in ""|http://*|https://*|mailto:*|\#*) continue ;; esac
    p="${t%%#*}"; [ -n "$p" ] || continue
    n=$((n + 1))
    case "$p" in /*) target="$ROOT$p" ;; *) target="$d/$p" ;; esac
    [ -e "$target" ] || broken="$broken $t"
  done < <(sed 's/`[^`]*`//g' "$f" | grep -oE '\]\([^)]+\)' | sed 's/^](//; s/)$//')
  [ "$n" -gt 0 ] || continue
  if [ -z "$broken" ]; then ok; else bad links "$f" "broken relative link(s):$broken"; fi
done <<< "$MD_FILES"

EXPECTED=$((PASSED + FAILED)); RC=0; [ "$FAILED" -eq 0 ] && [ "$EXPECTED" -ge 1 ] || RC=1
jq -n --arg h "$HEAD" --arg s "$STARTED" --arg e "$(date -Iseconds)" --argjson rc "$RC" \
  --argjson x "$EXPECTED" --argjson p "$PASSED" --argjson f "$FAILED" --rawfile fl "$FAILS" \
  '{head:$h, mode:"full", started_at:$s, ended_at:$e, exit_code:$rc,
    checks:{expected:$x, passed:$p, failed:$f},
    failures: ($fl | split("\n") | map(select(. != "") | split("\t") | {check:.[0], file:.[1], detail:.[2]}))}' \
  > "$OUT/verify_result.json.tmp" && mv "$OUT/verify_result.json.tmp" "$OUT/verify_result.json"
echo "verify-docs: checks $PASSED/$EXPECTED passed, $FAILED failed -> $OUT/verify_result.json (exit $RC)"
[ "$EXPECTED" -ge 1 ] || echo "verify-docs: no checks ran; an empty run proves nothing (check DOCS_GLOBS)" >&2
exit "$RC"
