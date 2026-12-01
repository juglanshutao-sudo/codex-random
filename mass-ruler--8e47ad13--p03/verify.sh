#!/bin/sh
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export XDG_CACHE_HOME="$scratch/cache" MPLCONFIGDIR="$scratch/mpl" PYTHONDONTWRITEBYTECODE=1
python3 pilot.py > "$scratch/pilot.txt"
cmp evidence/pilot.txt "$scratch/pilot.txt"
python3 experiment.py --out "$scratch"
MASS_RULER_DATA="$scratch" python3 -m unittest -v
for file in population.csv summary.csv; do cmp "evidence/$file" "$scratch/$file"; done
gzip -dc evidence/trials.csv.gz > "$scratch/reference-trials.csv"
gzip -dc "$scratch/trials.csv.gz" > "$scratch/generated-trials.csv"
cmp "$scratch/reference-trials.csv" "$scratch/generated-trials.csv"
python3 figure.py "$scratch/summary.csv" "$scratch/boundaries.png"
test -s "$scratch/boundaries.png"
python3 point_limit.py | diff -u evidence/point-limit.csv -
