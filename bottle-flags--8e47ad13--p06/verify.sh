#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B evidence/probe.py > "$work/probe"
cmp evidence/v0.txt "$work/probe"
python3 -B -m unittest -v
python3 bottle_flags.py summary examples/i09n-start.csv --parameter SALNTY --parameter CTDSAL > "$work/salinity"
cmp examples/salinity.tsv "$work/salinity"
python3 bottle_flags.py cells examples/i09n-start.csv --station 2 --parameter SALNTY --flag 3 > "$work/recheck"
cmp examples/recheck.csv "$work/recheck"
python3 bottle_flags.py cross examples/i09n-start.csv --parameter SALNTY | diff -u examples/salinity-joint.csv -
