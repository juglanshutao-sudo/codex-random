#!/bin/sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
for side in left right; do
    case "$side" in left) n=31 ;; right) n=37 ;; esac
    python3 -c 'import json,sys
for i in range(int(sys.argv[1])):
    print(json.dumps(["hot",sys.argv[2]+str(i)]))' "$n" "$side" > "$d/rows"
    python3 rows.py pack "$d/rows" > "$d/$side"
done
.build/bucketjoin "$d/left" "$d/right" --tmp "$d" --budget 480 --record-max 88 --fanout 3 --trace
