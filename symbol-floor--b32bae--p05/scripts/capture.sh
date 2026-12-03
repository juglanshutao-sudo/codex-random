#!/bin/sh
# Compile and inspect the local system's zlib consumers in isolation.
set -eu
export LC_ALL=C
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
output=${1:?usage: capture.sh OUTPUT_DIRECTORY}
mkdir -p "$output"
output=$(cd "$output" && pwd)
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
cd "$build"
mkdir -p debian/floor-replay/usr/lib
cp "$root/fixtures/zlib/control" debian/control
cp "$root/fixtures/zlib/consumer.c" .
arch=$(dpkg --print-architecture)
cp "/var/lib/dpkg/info/zlib1g:$arch.symbols" "$output/zlib.symbols"
dpkg-query -W dpkg-dev binutils gcc "zlib1g:$arch" "zlib1g-dev:$arch" > "$output/packages.txt"
for side in old next
do
    set --
    if [ "$side" = next ]; then set -- -DUSE_COMBINE; fi
    object="debian/floor-replay/usr/lib/$side.so"
    (
      set -x
      cc -shared -nostdlib -fPIC "$@" consumer.c -Wl,-soname,fixture.so -o "$object" -lz
      readelf --dyn-syms --wide "$object" > "$output/$side.dynsym"
      readelf --version-info --wide "$object" > "$output/$side.verneed"
      dpkg-shlibdeps -O "$object" > "$output/$side.depends"
    ) 2>&1 | sed "s|$output/||g" > "$output/$side.commands"
    # Also check pipeline outputs, as POSIX sh's pipeline exit status is sed's.
    test -s "$output/$side.dynsym" && test -s "$output/$side.verneed"
    test -s "$output/$side.depends"
    if [ "${CAPTURE_ELF:-0}" = 1 ]; then cp "$object" "$output/$side.so"; fi
done
