#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
python3 tests.py
python3 concordance.py audit examples/ledger.csv > "$temp/ledger"
cmp "$temp/ledger" evidence/example.jsonl
cp examples/ledger.csv "$temp/invalid.csv"
echo 'bad,unissued,1752-09-09,england,civil' >> "$temp/invalid.csv"
echo 'ok,September,1752-09-14,england,civil' >> "$temp/invalid.csv"
status=0
python3 concordance.py audit "$temp/invalid.csv" > "$temp/invalid" || status=$?
test "$status" = 1
python3 - "$temp/invalid" <<'PY'
import json,sys
rows = [json.loads(x) for x in open(sys.argv[1])]
assert rows[-2]['status']=='invalid' and rows[-2]['csv_end_line']==6
assert rows[-1]['status']=='resolved' and rows[0]['source']=='Feb. 11 1731/32 O.S.'
assert rows[1]['alternatives'][0]['inclusive_days']==2
PY
python3 concordance.py day 2361221 > "$temp/day"
python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["england"]=="1752-09-02"' "$temp/day"
