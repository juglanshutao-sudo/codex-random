#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
cache=$(mktemp -d)
trap 'rm -rf "$cache"' EXIT
export MPLCONFIGDIR="$cache/mpl" XDG_CACHE_HOME="$cache"
out="evidence/v3"
mkdir -p "$out"
python pilot_v0.py > "$out/pilot-v0.txt"
python -m unittest -v
python study.py --out "$out"
python diagnostics.py --out "$out"
python case.py --amplitude 5 > "$out/example.txt"
