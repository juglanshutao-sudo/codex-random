#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
cache=$(mktemp -d)
trap 'rm -rf "$cache"' EXIT
export MPLCONFIGDIR="$cache/mpl" XDG_CACHE_HOME="$cache"
python pilot_v0.py > evidence/pilot-v0.txt
python -m unittest -v
python study.py
python case.py --amplitude 5 > evidence/example.txt
