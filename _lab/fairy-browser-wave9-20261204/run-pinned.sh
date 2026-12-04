#!/usr/bin/env bash
set -euo pipefail
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(realpath "$1")"
OUT="$(realpath -m "$2")"
MODE="$3"
PIN=2cb25abb990d5c673b575d37a2c48078cc350a00
case "$MODE" in
  comma) PROJ=comma-tide--4870ed28--p10; TREE=715b7a6a48c43b48bfb832aa530b0227b7a7e7dc;;
  relay) PROJ=relay-matinee--2c70a828--p09; TREE=590fb8f623aa557049d903470e171a00f5e967bd;;
  *) exit 2;;
esac
[[ "$(git -C "$REPO" rev-parse "$PIN:$PROJ")" == "$TREE" ]]
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT/$MODE" "$WORK/home"
git -C "$REPO" archive "$PIN" "$PROJ" | tar -x -C "$WORK"
printf '%s\t%s\t%s\n' "$PIN" "$TREE" "$PROJ" > "$OUT/$MODE/subject.tsv"
env -i PATH="$PATH" HOME="$WORK/home" PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 python -B "$QA/browser.py" "$MODE" "$WORK/$PROJ" "$OUT/$MODE" 2>&1 | tee "$OUT/$MODE/run.log"
