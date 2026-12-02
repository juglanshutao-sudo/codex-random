#!/bin/sh
# Recreate three KiCad-native exports from the included reference board.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
out=${1:-"$here"}
mkdir -p "$out"
runtime=$(mktemp -d)
trap 'rm -rf "$runtime"' EXIT
export XDG_CACHE_HOME="$runtime/cache" XDG_DATA_HOME="$runtime/data" XDG_CONFIG_HOME="$runtime/config"
export LC_ALL=C
kicad-cli version
for variant in mm mm-negated inch; do
    case "$variant" in
        mm) set -- --units mm ;;
        mm-negated) set -- --units mm --bottom-negate-x ;;
        inch) set -- --units in ;;
    esac
    kicad-cli pcb export pos --side both --smd-only --format csv --use-drill-file-origin "$@" -o "$out/$variant.csv" "$here/triangle.kicad_pcb"
done
