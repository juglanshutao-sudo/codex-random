#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
out=${1:-demo/v3/replay}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1
zone=America/New_York
fall_start=2024-11-03T04:00:00Z
end=2024-11-03T09:00:01Z
python3 gage.py ledger data/fall-window.geojson --zone "$zone" > "$out/fall-ledger.csv"
python3 gage.py ledger data/ice.csv --zone America/Boise --approval Approved --qualifier ICE --qualifier ESTIMATED > "$out/ice-ledger.csv"
python3 gage.py diff data/fall-window.geojson data/SYNTHETIC-after.geojson --zone "$zone" > "$out/synthetic-diff.csv"
python3 gage.py coverage data/fall-day.geojson --zone "$zone" --minutes 15 --start "$fall_start" --end 2024-11-04T05:00:00Z --receipt "$out/fall-day.receipt.json" > "$out/fall-day.csv"
python3 gage.py coverage data/spring-day.geojson --zone "$zone" --minutes 15 --start 2024-03-10T05:00:00Z --end 2024-03-11T04:00:00Z --receipt "$out/spring-day.receipt.json" > "$out/spring-day.csv"
python3 gage.py coverage data/fall-window.geojson --zone "$zone" --minutes 15 --start "$fall_start" --end "$end" --receipt "$out/window-day.receipt.json" > "$out/window-day.csv"
for report in days gaps off-grid; do
    python3 gage.py coverage data/SYNTHETIC-after.geojson --zone "$zone" --minutes 15 --start "$fall_start" --end "$end" --report "$report" --receipt "$out/synthetic-$report.receipt.json" > "$out/synthetic-$report.csv"
done
