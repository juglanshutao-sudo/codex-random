#!/usr/bin/env bash
set -euo pipefail
TESSERA="$(realpath "$1")"
BOBBIN="$(realpath "$2")"
OUT="$(realpath -m "$3")"
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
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
  fc-match :lang=zh
  "$REAL_CHROMIUM" --version
  python -V
} | tee "$OUT/environment.txt"

run_case() {
  local case_name="$1" SRC="$2" PIN="$3" p="$4" expected="$5" command="$6" rc actual
  local dst="$OUT/$case_name" copy="$WORK/projects/$case_name"
  mkdir -p "$dst" "$copy"
  if [[ "$(git -C "$SRC" rev-parse HEAD)" != "$PIN" ]]; then
    printf '%s\t%s\t%s\n' "$case_name" "$p" 125 >> "$OUT/results.tsv"
    echo "Wrong commit: $case_name" > "$dst/check.log"
    return
  fi
  actual="$(git -C "$SRC" rev-parse "HEAD:$p")"
  printf '%s\n' "$actual" > "$dst/project-tree.txt"
  if [[ "$actual" != "$expected" ]]; then
    echo 'Pinned project tree mismatch' > "$dst/check.log"
    printf '%s\t%s\t%s\n' "$case_name" "$p" 125 >> "$OUT/results.tsv"
    return
  fi
  if ! git -C "$SRC" archive "$PIN" "$p" | tar -x -C "$copy"; then
    printf '%s\t%s\t%s\n' "$case_name" "$p" 126 >> "$OUT/results.tsv"
    echo "Source extraction failed: $case_name" > "$dst/check.log"
    return
  fi
  set +e
  ( cd "$copy/$p" && env -i HOME="$WORK/home" PATH="$WORK/bin:$PATH" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 REAL_CHROMIUM="$REAL_CHROMIUM" CHROMIUM="$WORK/bin/chromium" QA="$QA" CAPTURE="$dst" timeout 200s bash -eu -o pipefail -c "$command" ) 2>&1 | tee "$dst/check.log"
  rc=${PIPESTATUS[0]}
  set -e
  printf '%s\t%s\t%s\n' "$case_name" "$p" "$rc" >> "$OUT/results.tsv"
}

TPIN=7344ae0bbfc2320144e2e2e4c1c3a69cadd90085
BPIN=91fd06b07fb2e63b6831924ab5b732bb3ecbb2f3
T=tessera-ledger
TTREE=aa1d6f1fb987b947fc54d5ba6d152e4b56f8fa77
B=bobbin-backtrack--b32bae--p09
BTREE=22037135b393f59a076a7b272756776c00837e65
run_case tessera-shipped "$TESSERA" "$TPIN" "$T" "$TTREE" 'python -u -B tests/browser_check.py --loopback'
run_case tessera-reference "$TESSERA" "$TPIN" "$T" "$TTREE" 'python -u -B "$QA/extra.py" tessera "$PWD" "$CAPTURE"'
run_case bobbin-shipped "$BOBBIN" "$BPIN" "$B" "$BTREE" 'python -u -B tests/r1_oracle.py; python -u -B tests/r1_flow.py --out "$CAPTURE/fresh"'
run_case bobbin-confirmed "$BOBBIN" "$BPIN" "$B" "$BTREE" 'python -u -B "$QA/extra.py" bobbin "$PWD" "$CAPTURE"'
awk -F '\t' 'NR>1 && $3!=0 {failed=1} END {exit failed}' "$OUT/results.tsv"
