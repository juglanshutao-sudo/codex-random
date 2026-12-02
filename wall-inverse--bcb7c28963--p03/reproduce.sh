#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
out="${1:-results}"
export PYTHONDONTWRITEBYTECODE=1
export XDG_CACHE_HOME="${XDG_CACHE_HOME:-${TMPDIR:-/tmp}/wall-inverse-cache}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-$XDG_CACHE_HOME/matplotlib}"
mkdir -p "$XDG_CACHE_HOME" "$MPLCONFIGDIR"
python -m unittest discover -s tests
python v0.py --out "$out"
python experiment.py --out "$out"
python robustness.py --out "$out"
python fit.py examples/plaster-wide.csv --out "$out/example-fit"
python verify.py --out "$out"
python verify_stress.py --out "$out"
