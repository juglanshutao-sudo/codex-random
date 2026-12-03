#!/bin/sh
# Run from this project's directory. No stored output is modified.
set -eu
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
python -B probe.py > "$scratch/v0.csv"
cmp evidence/v0.csv "$scratch/v0.csv"
python -B run.py study --out "$scratch/study" > "$scratch/table.txt"
cmp evidence/table.txt "$scratch/table.txt"
python -B run.py report "$scratch/study" > "$scratch/reopened.txt"
cmp "$scratch/table.txt" "$scratch/reopened.txt"
for name in hits.csv.gz summary.csv; do
    cmp "evidence/study/$name" "$scratch/study/$name"
done
python -B verify.py "$scratch/study"
python -B -m unittest -v
python -B run.py measure --grid 24 --rect 0.63 0.025 --angle 43 --seed 17 --repeats 1024 --out "$scratch/own"
python -B run.py measure --grid 8 --radius 0.12 --repeats 64 --out "$scratch/disk"
if python -B run.py measure --grid 16 --rect 1 1 --angle 45 --out "$scratch/rejected"; then
    exit 1
fi
test ! -e "$scratch/rejected"
echo 'Raw output and reconstructed results match the archived experiment.'
