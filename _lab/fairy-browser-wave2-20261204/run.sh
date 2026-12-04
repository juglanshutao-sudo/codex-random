#!/usr/bin/env bash
set -euo pipefail
SRC="$(realpath "$1")"
OUT="$(realpath -m "$2")"
QA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PIN=2cb25abb990d5c673b575d37a2c48078cc350a00
[[ "$(git -C "$SRC" rev-parse HEAD)" == "$PIN" ]]
mkdir -p "$OUT"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
printf 'project\texit\n' > "$OUT/results.tsv"

# Dependency downloads are runner setup, not executed by project code.
python3 -m venv "$WORK/venv"
source "$WORK/venv/bin/activate"
python -m pip install 'playwright==1.62.0' 'PyMuPDF==1.26.6'
python -m playwright install --with-deps chromium
if ! fc-list :lang=zh | grep -q .; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends fonts-noto-cjk
fi
REAL_CHROMIUM="$(python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')"
test -x "$REAL_CHROMIUM"
export REAL_CHROMIUM
mkdir "$WORK/bin" "$WORK/home"
cat > "$WORK/bin/chromium" <<'WRAP'
#!/bin/sh
exec "$REAL_CHROMIUM" --disable-background-networking --host-resolver-rules='MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1, EXCLUDE rack.test' "$@"
WRAP
chmod +x "$WORK/bin/chromium"
CHROMIUM="$WORK/bin/chromium"
{
 printf 'commit=%s\n' "$PIN"
 "$REAL_CHROMIUM" --version
 python -V
 node -v
 fc-match ':lang=zh'
} | tee "$OUT/environment.txt"

run_case() {
  local p="$1" expected="$2" rc
  shift 2
  local dst="$OUT/$p"
  mkdir -p "$dst" "$WORK/projects/$p"
  local actual
  actual="$(git -C "$SRC" rev-parse "HEAD:$p")"
  printf '%s\n' "$actual" > "$dst/project-tree.txt"
  if [[ "$actual" != "$expected" ]]; then
    echo 'Pinned project tree mismatch' > "$dst/check.log"
    printf '%s\t%s\n' "$p" 125 >> "$OUT/results.tsv"
    return
  fi
  cp -a "$SRC/$p/." "$WORK/projects/$p/"
  set +e
  (cd "$WORK/projects/$p" && env -i HOME="$WORK/home" PATH="$WORK/bin:$PATH"       LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 REAL_CHROMIUM="$REAL_CHROMIUM" CHROMIUM="$CHROMIUM"       QA="$QA" CAPTURE="$dst" bash -eu -o pipefail -c "$*") 2>&1 | tee "$dst/check.log"
  rc=${PIPESTATUS[0]}
  set -e
  printf '%s\t%s\n' "$p" "$rc" >> "$OUT/results.tsv"
}

run_case sunset-chaser aa46762c0647071f884df9ad943851eabba4d264  'python "$QA/independent_ui.py" sunset "$PWD" "$CAPTURE"'
run_case chladni-sand-lab 80425ea27d1e48a719dd82b2abbc18fe0eb80bd7  'python "$QA/independent_ui.py" chladni "$PWD" "$CAPTURE"'
run_case flag-description-desk--c42c47--p07 68360883ba434ec68d8b7f80e8aa57aac4e75133  'python tools/verify.py "$CAPTURE/interaction"; test -s "$CAPTURE/interaction/results.json"'
run_case rack-and-reckon--789b--p09 b4f11bf23f308e17186d3a3adc9b5c9838d6f0fe  'bash verify.sh --browser; python tools/play.py "$CAPTURE" > "$CAPTURE/results.json"; cmp evidence/campaign.json "$CAPTURE/campaign.json"; test -s "$CAPTURE/mobile.png"'
cat "$OUT/results.tsv"
awk -F '\t' 'NR>1 && $2!=0 {bad=1} END {exit (NR!=5 || bad)}' "$OUT/results.tsv"
