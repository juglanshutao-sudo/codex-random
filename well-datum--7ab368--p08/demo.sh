#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ "$#" != 1 ]; then
    echo 'Usage: sh demo.sh NEW_OUTPUT_DIRECTORY' >&2
    exit 2
fi
exec python3 "$base/well_datum.py" --readings "$base/examples/readings.csv" \
    --published "$base/examples/published.csv" --revised "$base/examples/revised.csv" \
    --transforms "$base/examples/transforms.csv" --out "$1"
