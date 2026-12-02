#!/bin/sh
# Replay the USBC card, stop on two pending strikes, then demonstrate a correction.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
game="$tmp/card.json"
run() { python3 ledger.py "$@"; }
run new "$game"
run roll "$game" 8- 5/ 35 81 71 X 9/ X X
run roll "$game" 8
run roll "$game" / 6
run fix "$game" 3 45
run export "$game"
run history "$game"
