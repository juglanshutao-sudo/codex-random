#!/usr/bin/env bash
set -euo pipefail
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(realpath "$1")"
OUT="$(realpath -m "$2")"
PIN=2cb25abb990d5c673b575d37a2c48078cc350a00
PROJ=night-shift-duet--4e21931763--p10
TREE=0fec170299806987a646b49393c73b7cd5a7d3e2
[[ "$(git -C "$REPO" rev-parse "$PIN:$PROJ")" == "$TREE" ]]
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT" "$WORK/home"
git -C "$REPO" archive "$PIN" "$PROJ/K17.html" "$PROJ/recording/night-shift.mp3" | tar -x -C "$WORK"
printf '%s\t%s\t%s\n' "$PIN" "$TREE" "$PROJ" > "$OUT/subject.tsv"
python -B "$QA/static.py" "$WORK/$PROJ" | tee "$OUT/static.json"
env -i PATH="$PATH" HOME="$WORK/home" PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 python -B "$QA/k17-browser.py" "$WORK/$PROJ" "$OUT" 2>&1 | tee "$OUT/run.log"
