#!/bin/sh
# Rebuild the fictional calibration in a fresh output directory.
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
out=${1:?supply a new output directory}
mkdir -p "$out"
cd "$out"
run() { python3 "$base/folio.py" "$@"; }
run new birch.json --stock 3 --kerf .16 --step .04 --machine "Demo bed 02" --material "Birch, sample lot B" --source "Illustrative dimensions; no physical cut"
run coupon birch.json comb.svg
run log birch.json 3 tight --source "Illustrative test result"
run log birch.json 4 snug --opening 3.00 --source "Illustrative caliper reading, no physical cut"
run log birch.json 5 slip --source "Illustrative test result"
run select birch.json 2
run pair birch.json pair.svg --width 10
run check birch.json comb.svg
run check birch.json pair.svg
