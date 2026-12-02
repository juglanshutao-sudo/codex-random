#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python3 evidence/v0/probe.py
python3 seamseed.py data/ge-wlf.ms3
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
python3 tools/scenarios.py "$base"
for case_name in removed duplicate shuffled rate bad-crc
do
    cmp "$base/$case_name.ms3" "demo/scenarios/$case_name.ms3"
    code=0
    python3 seamseed.py "demo/scenarios/$case_name.ms3" || code=$?
    if [ "$case_name" = bad-crc ]; then test "$code" -eq 1; else test "$code" -eq 0; fi
done
python3 -m unittest discover -s tests -v
