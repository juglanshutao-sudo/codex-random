#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 evidence/probe.py > "$work/v0.txt"
cmp evidence/v0.txt "$work/v0.txt"
python3 -m unittest -v test_paula_map
python3 paula_map.py examples/openmpt-loader.mod > "$work/loader.txt"
cmp "$work/loader.txt" evidence/loader.txt
python3 paula_map.py --json examples/openmpt-loader.mod > "$work/loader.json"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert len(d["samples"])==31 and d["samples"][0]["byte_range"]==[4156,5400]' "$work/loader.json"
head -c 1060 examples/openmpt-loader.mod > "$work/cut.mod"
if python3 paula_map.py "$work/cut.mod" > "$work/stdout" 2> "$work/stderr"; then exit 1; else test "$?" = 2; fi
test ! -s "$work/stdout"
printf '%s\n' 'CLI report, reopened JSON and malformed-file status verified.'
python3 paula_map.py examples/openmpt-loader.mod --slot 1 | diff -u evidence/slot1.json -
