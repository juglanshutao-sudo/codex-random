#!/bin/sh
set -eu
cd "$(dirname "$0")"
target=${1:?Usage: sh demo.sh NEW_OUTPUT_DIRECTORY}
mkdir "$target"
project="$target/lakeside.json"
python3 -B ladder.py new "$project" --dict examples/lakeside.txt --title "Mist on the lake" --start LAKE --end MIST
python3 -B ladder.py check "$project" > "$target/ambiguous.json"
python3 -B ladder.py suggest "$project" > "$target/suggestions.json"
python3 -B ladder.py edit "$project" --block MIKE
python3 -B ladder.py check "$project" > "$target/unique.json"
python3 -B ladder.py export "$project" "$target/worksheets" --unique-only
python3 -B -m unittest -v > "$target/tests.txt" 2>&1
