#!/usr/bin/env bash
set -euo pipefail
SRC="$(realpath "$1")"
OUT="$(realpath -m "$2")"
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PIN=2cb25abb990d5c673b575d37a2c48078cc350a00
[[ "$(git -C "$SRC" rev-parse HEAD)" == "$PIN" ]]
git -C "$SRC" diff --exit-code --
mkdir -p "$OUT"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
printf 'case\tproject\texit\n' > "$OUT/results.tsv"

python3 -m venv "$WORK/venv"
source "$WORK/venv/bin/activate"
python -m pip install 'playwright==1.62.0' 'PyMuPDF==1.26.6'
python -m playwright install --with-deps chromium
REAL_CHROMIUM="$(python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')"
test -x "$REAL_CHROMIUM"
export REAL_CHROMIUM
mkdir "$WORK/bin" "$WORK/home"
cat > "$WORK/bin/chromium" <<'WRAP'
#!/bin/sh
exec "$REAL_CHROMIUM" --disable-background-networking --proxy-server=http://127.0.0.1:1 --host-resolver-rules='MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1' "$@"
WRAP
chmod +x "$WORK/bin/chromium"
{
  printf 'commit=%s\n' "$PIN"
  "$REAL_CHROMIUM" --version
  python -V
} | tee "$OUT/environment.txt"

run_case() {
  local case_name="$1" p="$2" expected="$3" command="$4" rc actual
  local dst="$OUT/$case_name" copy="$WORK/projects/$case_name"
  mkdir -p "$dst" "$copy"
  actual="$(git -C "$SRC" rev-parse "HEAD:$p")"
  printf '%s\n' "$actual" > "$dst/project-tree.txt"
  if [[ "$actual" != "$expected" ]]; then
    echo 'Pinned project tree mismatch' > "$dst/check.log"
    printf '%s\t%s\t%s\n' "$case_name" "$p" 125 >> "$OUT/results.tsv"
    return
  fi
  git -C "$SRC" archive "$PIN" "$p" | tar -x -C "$copy"
  set +e
  ( cd "$copy/$p" && env -i HOME="$WORK/home" PATH="$WORK/bin:$PATH" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 REAL_CHROMIUM="$REAL_CHROMIUM" CHROMIUM="$WORK/bin/chromium" QA="$QA" CAPTURE="$dst" timeout 150s bash -eu -o pipefail -c "$command" ) 2>&1 | tee "$dst/check.log"
  rc=${PIPESTATUS[0]}
  set -e
  printf '%s\t%s\t%s\n' "$case_name" "$p" "$rc" >> "$OUT/results.tsv"
}

T=turnleaf-folio--5fb1bc7f--p13
TTREE=709f100ba4a02b0e1a1f81fc85f6f595370b2001
run_case turnleaf-storage "$T" "$TTREE" '
  set +e
  rm -f evidence/v2/{a,b}.png # archived historical screenshots are not fresh receipts
  python -B tools/storage_check.py >"$CAPTURE/storage.json"
  rc=$?
  cp -t "$CAPTURE" evidence/v2/{a,b}.png 2>/dev/null
  cat "$CAPTURE/storage.json"
  exit "$rc"'
# Isolated project copy and fixture namespace per case, so a failing check cannot prevent the other receipts.
S=sewing-stations--1b487f9b--p12
STREE=fba2710cd92ca2aab8cd6ce42dbcd2114f9f9c20
run_case sewing-single-pdf "$S" "$STREE" 'python -B tests/browser.py "$CAPTURE"; python -B tests/measure.py "$CAPTURE"'
run_case sewing-tiles "$S" "$STREE" 'python -B -u tests/tiles.py "$CAPTURE"'
awk -F '\t' 'NR>1 && $3!=0 {failed=1} END {exit failed}' "$OUT/results.tsv"
