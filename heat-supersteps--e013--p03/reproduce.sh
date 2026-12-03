#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
dest=${1:-results}
mkdir -p "$dest"
# Keep Matplotlib's font cache temporary, including on read-only home directories.
cache=$(mktemp -d "$dest/.mpl-cache.XXXXXX")
trap 'rm -rf "$cache"' EXIT
export MPLCONFIGDIR="$cache" XDG_CACHE_HOME="$cache"
python v0_probe.py > "$dest/v0.json"
python -m unittest -v test_heat test_review test_internal
python study.py run --out "$dest"
python dense_audit.py --out "$dest"
python figure.py --out "$dest"
python internal_errors.py --out "$dest"
python internal_figure.py --out "$dest"
