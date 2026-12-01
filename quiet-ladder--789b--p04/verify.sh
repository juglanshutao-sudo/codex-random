#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
run_dir=$(mktemp -d)
trap 'rm -rf "$run_dir"' EXIT
export XDG_CACHE_HOME="$run_dir" PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$run_dir/matplotlib"
python3 experiment.py --out "$run_dir/replay"
python3 check.py "$run_dir/replay"
