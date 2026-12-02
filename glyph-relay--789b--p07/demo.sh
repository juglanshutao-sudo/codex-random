#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=${1:-invitation.audit.json}
fonts=(--font examples/fonts/Dispatch.ttf --font examples/fonts/Archive.ttf --font examples/fonts/NaskhDesk.ttf --font examples/fonts/Signals.ttf)
python glyph_relay.py audit --text examples/invitation.txt "${fonts[@]}" --out "$out"
python glyph_relay.py replay "$out" --text examples/invitation.txt "${fonts[@]}"
