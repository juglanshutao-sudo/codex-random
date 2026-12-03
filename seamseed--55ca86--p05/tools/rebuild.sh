#!/bin/sh
# Rebuild using only bundled observations and the pinned external reference library.
set -eu
cd "$(dirname "$0")/.."
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
curl -fsSL https://codeload.github.com/EarthScope/libmseed/tar.gz/refs/tags/v3.1.9 -o "$build/lib.tgz"
echo "eadbdd479c2c5c3e69124df9bcff264a80f629047a5683d206196b6715d94ee0  $build/lib.tgz" | sha256sum -c -
tar -xzf "$build/lib.tgz" -C "$build"
lib="$build/libmseed-3.1.9"
make -C "$lib" static
cc -O2 -Wall -Wextra -I"$lib" tools/repack.c "$lib/libmseed.a" -lm -o "$build/repack"
"$build/repack" data/ge-wlf.ms2 "$build/verified.ms3"
cmp "$build/verified.ms3" data/ge-wlf.ms3
