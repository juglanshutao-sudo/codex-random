#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -m unittest -v test_game test_edition
python3 probe.py > "$tmp/probe"
cmp "$tmp/probe" evidence/core.jsonl
python3 campaign.py "$tmp/campaign"
for f in campaign/*.json campaign/*.md; do
    cmp "$f" "$tmp/$f"
done
python3 spore.py generate 20 > "$tmp/board.json"
python3 spore.py solve "$tmp/board.json" > "$tmp/sol.json"
moves=$(python3 -c "import json,sys; print(' '.join(t['move'] for t in json.load(open(sys.argv[1]))['turns']))" "$tmp/sol.json")
python3 spore.py replay "$tmp/board.json" $moves > "$tmp/replay"
python3 -c "import json,sys;assert json.load(open(sys.argv[1]))['won']" "$tmp/replay"
python3 spore.py print "$tmp/board.json" "$tmp/one.pdf"
if python3 spore.py replay "$tmp/board.json" Z9; then exit 1; fi
if python3 spore.py solve "$tmp/sol.json"; then exit 1; fi
echo 'Campaign regeneration, oracle, seed replay, PDF export, and errors checked.'
