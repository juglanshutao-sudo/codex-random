#!/usr/bin/env bash
set -euo pipefail
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BASE="$(realpath "$1")"
GALLEY="$(realpath "$2")"
OVEN="$(realpath "$3")"
OUT="$(realpath -m "$4")"
mkdir -p "$OUT"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
printf 'case\tproject\texit\n' > "$OUT/results.tsv"
python3 -m venv "$WORK/venv"
source "$WORK/venv/bin/activate"
python -m pip install 'playwright==1.62.0'
python -m playwright install --with-deps chromium
REAL_CHROMIUM="$(python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')"
test -x "$REAL_CHROMIUM"
mkdir "$WORK/bin" "$WORK/home"
cat > "$WORK/bin/chromium" <<'WRAP'
#!/bin/sh
exec "$REAL_CHROMIUM" --disable-background-networking --host-resolver-rules='MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1' "$@"
WRAP
chmod +x "$WORK/bin/chromium"
"$REAL_CHROMIUM" --version | tee "$OUT/browser.txt"
unpack(){
    local repo="$1" pin="$2" path="$3" tree="$4" name="$5"
    [[ "$(git -C "$repo" rev-parse HEAD)" == "$pin" ]]
    git -C "$repo" diff --exit-code -- "$path"
    [[ "$(git -C "$repo" rev-parse "HEAD:$path")" == "$tree" ]]
    mkdir "$WORK/$name"
    git -C "$repo" archive "$pin" "$path" | tar -x -C "$WORK/$name"
    printf '%s\t%s\t%s\n' "$name" "$pin" "$tree" >> "$OUT/subjects.tsv"
}
G=galley-harbor--ad33--p11
O=oven-tide--ece7--p09
unpack "$BASE" 2cb25abb990d5c673b575d37a2c48078cc350a00 "$G" 61f98b106aa60ab1292efde0f5596e4551d25089 base
unpack "$GALLEY" a289b238ab91bd970bcdff8df331b789e7034237 "$G" 6bea64ea1e6f8150a6d4a47e9292a04a3dea8512 galley
unpack "$OVEN" bdbfa1c7bd524cb49306d6089b9eaf9ad638ff39 "$O" f45758254a0262681598184973a007d6c9819c01 oven
run(){
    local name="$1" subj="$2" rc
    shift 2
    local dst="$OUT/$name"
    mkdir -p "$dst"
    set +e
    env -i HOME="$WORK/home" PATH="$PATH" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH="$(dirname "$(dirname "$(dirname "$REAL_CHROMIUM")")")" REAL_CHROMIUM="$REAL_CHROMIUM" CHROMIUM="$WORK/bin/chromium" "$@" 2>&1 | tee "$dst/check.log"
    rc=${PIPESTATUS[0]}
    set -e
    printf '%s\t%s\t%s\n' "$name" "$subj" "$rc" >> "$OUT/results.tsv"
}
run galley-baseline-discriminator "$G" python -B "$QA/galley-browser.py" baseline "$WORK/base/$G" "$OUT/galley-baseline-discriminator"
run galley-public-range "$G" python -B "$QA/galley-browser.py" public "$WORK/galley/$G" "$OUT/galley-public-range"
run galley-blind-ab "$G" python -B "$QA/galley-browser.py" ab "$WORK/galley/$G" "$OUT/galley-blind-ab"
run galley-blind-ba "$G" python -B "$QA/galley-browser.py" ba "$WORK/galley/$G" "$OUT/galley-blind-ba"
run oven-independent-indexeddb "$O" python -B "$QA/oven-browser.py" "$WORK/oven/$O" "$OUT/oven-independent-indexeddb/transaction.json"
cat "$OUT/results.tsv"
awk -F '\t' 'NR>1 && $3!=0 { bad=1 } END { exit bad || NR!=6 }' "$OUT/results.tsv"
