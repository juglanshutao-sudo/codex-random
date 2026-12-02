#!/bin/sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
python3 rows.py pack examples/orders.jsonl > "$d/orders.bin"
python3 rows.py pack examples/offers.jsonl > "$d/offers.bin"
.build/bucketjoin "$d/orders.bin" "$d/offers.bin" --budget 384 --record-max 80 --tmp "$d" --output "$d/pairs.bin" --trace
python3 rows.py pairs "$d/pairs.bin"
