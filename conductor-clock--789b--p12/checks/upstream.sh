#!/usr/bin/env bash
# Optional independent comparison. Run with an unpacked MIDICSV 1.1 distribution.
set -euo pipefail
cd "$(dirname "$0")/.."
dist="$(cd "${1:?Pass the unpacked midicsv-1.1 directory}" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$dist/csvmidi" examples/shutter-alley.midicsv "$tmp/rebuilt.mid"
cmp "$tmp/rebuilt.mid" examples/shutter-alley.mid
for pair in 'shutter-alley shutter' 'hapax-demo hapax'; do
  read -r sample evidence <<< "$pair"
  "$dist/midicsv" "examples/$sample.mid" | grep -E 'Header,|Marker_t|Cue_point_t|Tempo,|End_track' > "$tmp/events"
  cmp "$tmp/events" "evidence/$evidence-midicsv.txt"
done
python3 -B conductor.py export "$dist/test.mid" --format json > "$tmp/real.json"
cmp "$tmp/real.json" evidence/fourmilab-inspection.json
echo "External encoder reproduction, two independent event lists and original 13-track song verified"
