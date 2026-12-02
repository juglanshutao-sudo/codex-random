#!/bin/sh
set -eu
cd "$(dirname "$0")"
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
export PYTHONDONTWRITEBYTECODE=1 XDG_CACHE_HOME="$build/cache" XDG_CONFIG_HOME="$build/config"
mkdir -p "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME"
node test.js
node print.js examples/fieldbook.blz "$build/roll.svg"
cmp "$build/roll.svg" examples/fieldbook.svg
printf 'plate "Bad"\n  field zor\n' > "$build/bad.blz"
if node print.js "$build/bad.blz" "$build/roll.svg" 2>"$build/err"; then exit 1; fi
grep -q 'bad.blz:2:9:' "$build/err"
cmp "$build/roll.svg" examples/fieldbook.svg
python evidence/probe.py > "$build/probe"
cmp evidence/probe.txt "$build/probe"
python raster_test.py > "$build/raster"
cmp evidence/counterproof.txt "$build/raster"
cat "$build/raster"
python browser_test.py
