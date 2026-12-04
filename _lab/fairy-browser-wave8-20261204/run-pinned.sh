#!/usr/bin/env bash
# Trusted Linux runner with pinned Playwright installed. This script does not install or publish anything.
set -euo pipefail
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(realpath "$1")"
OUT="$(realpath -m "$2")"
ENGINE="$3"
PIN=2cb25abb990d5c673b575d37a2c48078cc350a00
TREE=5f7d6763eacf4317d24382c1f30111eac8d9bb11
PROJ=amber-vault--b7f31--p09
[[ "$ENGINE" == firefox || "$ENGINE" == webkit ]]
[[ "$(git -C "$REPO" rev-parse "$PIN:$PROJ")" == "$TREE" ]]
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT/$ENGINE" "$WORK/home"
git -C "$REPO" archive "$PIN" "$PROJ" | tar -x -C "$WORK"
printf '%s\t%s\t%s\n' "$PIN" "$TREE" "$PROJ" > "$OUT/$ENGINE/subject.tsv"
env -i PATH="$PATH" HOME="$WORK/home" PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 python -B "$QA/amber-alt-browser.py" "$ENGINE" "$WORK/$PROJ" "$OUT/$ENGINE" 2>&1 | tee "$OUT/$ENGINE/run.log"
