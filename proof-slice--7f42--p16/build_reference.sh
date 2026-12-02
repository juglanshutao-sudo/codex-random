#!/bin/sh
# Build the pinned upstream single-threaded checker using its config template.
set -eu
upstream=${1:?supply VIPR checkout path}
out=${2:?supply output directory}
mkdir -p "$out"
sed -e 's/^#cmakedefine VIPR_HAVE_SOPLEX/\/\* SoPlex disabled \*\//' \
    -e 's/@PROJECT_VERSION_MAJOR@/1/g' -e 's/@PROJECT_VERSION_MINOR@/1/g' \
    "$upstream/code/CMakeConfig.hpp.in" > "$out/CMakeConfig.hpp"
c++ -std=c++17 -O2 -I"$out" "$upstream/code/viprchk.cpp" -lgmpxx -lgmp -o "$out/viprchk"
