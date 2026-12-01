#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c evidence/source.sha256
work=$(mktemp -d .verify.XXXXXX)
trap 'rm -rf "$work"' EXIT
python3 pilot.py > "$work/pilot.json"
cmp "$work/pilot.json" evidence/pilot.json
python3 experiment.py suite --out "$work/data" > "$work/demo.txt"
cmp "$work/demo.txt" evidence/demo.txt
for f in pmf.csv summary.csv repeats.csv; do
    cmp "$work/data/$f" "evidence/data/$f"
done
python3 check.py "$work/data" > "$work/checks.json"
cmp "$work/checks.json" evidence/checks.json
python3 experiment.py case --population 1 --group-a 0 --first 0 --second 1 --p1 0,0 --p2 0,1 --out "$work/edge" --repeats 1
for scenario in impossible badprob repeatout; do
    case "$scenario" in
        impossible) args=(--first 1 --p1 0,0 --out "$work/rejected");;
        badprob) args=(--first 1 --p1 3,1 --out "$work/rejected");;
        repeatout) args=(--first 0 --p1 0,0 --out "$work/edge");;
    esac
    if python3 experiment.py case --population 1 --group-a 0 --second 1 --p2 0,1 "${args[@]}" >"$work/invalid.txt" 2>&1; then
        echo "Invalid scenario accepted: $scenario" >&2
        exit 1
    fi
done
cat "$work/checks.json"
python3 odds_surface.py > "$work/odds-surface.csv"
cmp "$work/odds-surface.csv" evidence/odds-surface.csv
