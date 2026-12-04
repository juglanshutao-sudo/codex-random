#!/usr/bin/env bash
set -euo pipefail
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(realpath "$1")"
OUT="$(realpath -m "$2")"
PIN=2cb25abb990d5c673b575d37a2c48078cc350a00
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT" "$WORK/home"
printf 'case\tcommit\ttree\texit\n' > "$OUT/results.tsv"
check(){
  local label="$1" project="$2" tree="$3" rc
  [[ "$(git -C "$REPO" rev-parse "$PIN:$project")" == "$tree" ]]
  mkdir -p "$OUT/$label" "$WORK/$label"
  git -C "$REPO" archive "$PIN" "$project" | tar -x -C "$WORK/$label"
  if env -i PATH="$PATH" HOME="$WORK/home" PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 python -B "$QA/browser.py" "$label" "$WORK/$label/$project" "$OUT/$label" 2>&1 | tee "$OUT/$label/run.log"; then rc=0; else rc=$?; fi
  printf '%s\t%s\t%s\t%s\n' "$label" "$PIN" "$tree" "$rc" >> "$OUT/results.tsv"
}
check dialect dialect-locker--05fda3--p13 94150228edb44cfe547c4cbacf1cb7090b647f4f
check train last-train-peepshow--4e21931763--p12 4bb9de8247ae17c9f88cb8cc62d19be352249fa6
awk -F '\t' 'NR>1 && $4!=0 { bad=1 } END { exit bad || NR!=3 }' "$OUT/results.tsv"
