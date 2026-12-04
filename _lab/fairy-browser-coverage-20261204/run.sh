#!/usr/bin/env bash
set -euo pipefail

SRC="$(realpath "$1")"
OUT="$(realpath -m "$2")"
QA_HELPERS="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export QA_HELPERS
PIN=2cb25abb990d5c673b575d37a2c48078cc350a00
[[ "$(git -C "$SRC" rev-parse HEAD)" == "$PIN" ]]
mkdir -p "$OUT"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
printf 'scope\tproject\texit\n' > "$OUT/results.tsv"

python3 -m venv "$WORK/venv"
# shellcheck disable=SC1091
source "$WORK/venv/bin/activate"
python -m pip install 'playwright==1.62.0' 'wcwidth==0.2.13'
python -m playwright install --with-deps chromium
npm install --prefix "$WORK/node" --no-audit --no-fund --ignore-scripts playwright@1.62.0
export NODE_PATH="$WORK/node/node_modules"
CHROMIUM_PATH="$(python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')"
test -x "$CHROMIUM_PATH"
export CHROMIUM_PATH CHROMIUM="$CHROMIUM_PATH"
mkdir "$WORK/bin"
ln -s "$CHROMIUM_PATH" "$WORK/bin/chromium"
export PATH="$WORK/bin:$PATH"
{
  printf 'commit=%s\n' "$PIN"
  printf 'browser_path=%s\n' "$CHROMIUM_PATH"
  "$CHROMIUM_PATH" --version
  python -V
  node -v
  fc-match 'DejaVu Sans'
} | tee "$OUT/environment.txt"

copy_test() {
  local p=$1
  mkdir -p "$WORK/projects/$p" "$OUT/$p"
  # The tests may write screenshots; only a copy of the pinned tracked tree
  # can be mutated. Neither the original checkout nor a project is published.
  cp -a "$SRC/$p/." "$WORK/projects/$p/"
  git -C "$SRC" rev-parse "HEAD:$p" > "$OUT/$p/project-tree.txt"
}

case_cue() {
  python cue_measure.py examples/sintel-en.vtt "$CAPTURE/sintel" --width 33 --lines 2 --cps 17
  python player_audit.py evidence/player-sample.vtt --font 'DejaVu Sans' --size 24 --width 90 > "$CAPTURE/proof-sample.json"
  python player_audit.py "$CAPTURE/sintel/captions.vtt" --font 'DejaVu Sans' --size 24 --width 420 > "$CAPTURE/proof-sintel.json"
  python - <<'PY'
import json, os, pathlib
root=pathlib.Path(os.environ["CAPTURE"])
x=json.loads((root/"proof-sample.json").read_bytes())
i=next(p for p in x["cues"] if "iiiiiiii" in p["lines"])
w=next(p for p in x["cues"] if "WWWWWWWW" in p["lines"])
assert not i["overflow"] and w["overflow"],(i,w)
y=json.loads((root/"proof-sintel.json").read_bytes())
assert y["cues"] and all(p["end"]>p["start"] and p["max_line_px"]>=0 for p in y["cues"])
print("Browser cases:",x["engine"],len(y["cues"]),sum(p["overflow"] for p in y["cues"]),i["max_line_px"],w["max_line_px"])
PY
}

case_ferry() {
  node tests/optics.cjs
  mkdir -p "$CAPTURE/player" "$CAPTURE/editing"
  node tests/browser.cjs "$CAPTURE/player"
  node tests/editing.cjs "$CAPTURE/editing"
}

case_darkroom() {
  node --test tests/collection.test.cjs tests/workbench.test.cjs tests/engine.test.cjs | tee "$CAPTURE/tap.txt"
  # Do not count a masked optional missing-browser skip as success.
  ! grep -Eq '(^| )# (SKIP|skipped) [1-9]|Requires Playwright' "$CAPTURE/tap.txt"
  python "$QA_HELPERS/independent_ui.py" darkroom "$PWD" "$CAPTURE"
}

case_cutback() {
  python -m unittest discover -s tests -v
  python "$QA_HELPERS/independent_ui.py" cutback "$PWD" "$CAPTURE"
}

case_flip() {
  python tests/checkpoints_browser.py
  python tests/browser.py
}

case_hex() {
  python tests/browser.py
}

case_custos() {
  python tests/browser.py --out "$CAPTURE"
}

run_case() {
  local scope=$1 p=$2 fn=$3 rc
  copy_test "$p"
  local CAPTURE="$OUT/$p"
  export CAPTURE
  printf '\n=== %s %s ===\n' "$scope" "$p"
  # Each project is attempted even if an earlier one fails. A subshell with
  # errexit enabled ensures a later passing command cannot mask a failure.
  export -f "$fn"
  set +e
  ( cd "$WORK/projects/$p" && bash -eu -o pipefail -c "$fn" ) 2>&1 | tee "$CAPTURE/check.log"
  rc=${PIPESTATUS[0]}
  set -e
  printf '%s\t%s\t%s\n' "$scope" "$p" "$rc" >> "$OUT/results.tsv"
  if [[ "$p" == flip-service--6e2fc8--p11 || "$p" == hex-courier--c714--p15 ]]; then
    mkdir -p "$CAPTURE/screens"
    for s in "$WORK/projects/$p"/evidence/*png; do
      [[ ! -e "$s" || "$s" -ot "$CAPTURE/check.log" ]] || cp "$s" "$CAPTURE/screens"
    done
  fi
}

run_case prior-browser-block cue-measure--8fd9--p05 case_cue
run_case prior-browser-block pinlight-ferry--e4635f3d--p09 case_ferry
run_case prior-browser-block afterimage-darkroom case_darkroom
run_case prior-browser-block cutback-room case_cutback
run_case separate-experience flip-service--6e2fc8--p11 case_flip
run_case separate-experience hex-courier--c714--p15 case_hex
run_case separate-experience custos-desk--7cefd08fc5--p12 case_custos
cat "$OUT/results.tsv"
awk -F '\t' 'NR>1 && $3!=0 {bad=1} END {exit bad}' "$OUT/results.tsv"
