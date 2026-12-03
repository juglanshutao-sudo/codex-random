#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export PYTHONDONTWRITEBYTECODE=1
out=${1:?provide an output directory}
mkdir -p "$out"
run() { python3 "$root/rows.py" "$@"; }
run encode "$root/examples/predicate-a.txt" "$out/a.roar"
run encode "$root/examples/predicate-b.txt" "$out/b.roar"
run and "$out/a.roar" "$out/b.roar" "$out/match.roar"
run info "$out/a.roar"
run decode "$out/match.roar"
run rank "$out/match.roar" 65536
run select "$out/match.roar" 2
run count "$out/match.roar" 65534 65539
