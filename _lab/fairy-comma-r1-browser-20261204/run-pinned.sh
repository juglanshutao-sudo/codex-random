#!/usr/bin/env bash
set -euo pipefail
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(realpath "$1")"
CANDIDATE_REPO="$(realpath "${3:-$1}")"
OUT="$(realpath -m "$2")"
PROJ=comma-tide--4870ed28--p10
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT" "$WORK/home"
printf 'case\tcommit\ttree\texit\n' > "$OUT/results.tsv"
check(){
  local label="$1" pin="$2" tree="$3" rc hostrepo="$REPO"
  [[ "$label" != candidate ]] || hostrepo="$CANDIDATE_REPO"
  [[ "$(git -C "$hostrepo" rev-parse "$pin:$PROJ")" == "$tree" ]]
  mkdir -p "$OUT/$label" "$WORK/$label"
  git -C "$hostrepo" archive "$pin" "$PROJ" | tar -x -C "$WORK/$label"
  if env -i PATH="$PATH" HOME="$WORK/home" PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 python -B "$QA/browser.py" "$label" "$WORK/$label/$PROJ" "$OUT/$label" 2>&1 | tee "$OUT/$label/run.log"; then rc=0; else rc=$?; fi
  printf '%s\t%s\t%s\t%s\n' "$label" "$pin" "$tree" "$rc" >> "$OUT/results.tsv"
}
check base 2cb25abb990d5c673b575d37a2c48078cc350a00 715b7a6a48c43b48bfb832aa530b0227b7a7e7dc
check candidate 034dca0342b6ac25d74f8008b125e7e21390513f c0f879f2f9afd0b8898e7aff91775cb1a74926c4
awk -F '\t' 'NR>1 && $4!=0 { bad=1 } END { exit bad || NR!=3 }' "$OUT/results.tsv"
