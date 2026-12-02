#!/bin/sh
set -eu
out=${1:?Usage: sh examples/proof.sh OUTPUT_DIRECTORY}
mkdir -p "$out"
python3 -B tint.py fit data/train.csv "$out/model.json"
python3 -B tint.py inverse "$out/model.json" 100 95 80 65 50 35 20 10 > "$out/correction.csv"
python3 -B tint.py predict "$out/model.json" 0 10 25 50 75 90 100 > "$out/predictions.csv"
python3 -B tint.py evaluate "$out/model.json" data/holdout.csv > "$out/proof.json"
python3 -B tint.py evaluate "$out/model.json" data/new-stock.csv > "$out/before.json"
python3 -B tint.py refit "$out/model.json" data/feedback.csv "$out/updated.json"
python3 -B tint.py evaluate "$out/updated.json" data/new-stock.csv > "$out/after.json"
python3 -B tint.py fit data/fogra-train.csv "$out/fogra-model.json"
python3 -B tint.py evaluate "$out/fogra-model.json" data/fogra-holdout.csv > "$out/fogra-transfer.json"
python3 -B transfer.py --out "$out/transfer"
