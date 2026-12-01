#!/usr/bin/env bash
# Run from a checkout containing the projects. Each case writes to a new temp directory.
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export PYTHONDONTWRITEBYTECODE=1
if [[ $# -eq 0 ]]; then
  set -- p01 p02 p03 p04 p05 p06 p07 p08 p09 p10 p11 p12 p13 p14 p15 p16
fi
for slot in "$@"; do
  cd "$root"/*--5abd1a--"$slot"
  mkdir "$out/$slot"
  dest="$out/$slot"
  case "$slot" in
    p01) python3 -m unittest -q
         python3 phase_walk.py study --out "$dest/data" > "$dest/log"
         diff -rq evidence/main "$dest/data"
         python3 boundary.py --out "$dest/boundary"
         diff -rq evidence/boundary "$dest/boundary"
         python3 verify_boundary.py "$dest/boundary" ;;
    p02) python3 -m unittest -q
         python3 study.py --out "$dest/data" > "$dest/log"
         diff -rq evidence/primary "$dest/data"
         python3 scale_audit.py > "$dest/scale.json"
         cmp evidence/v2-scale.json "$dest/scale.json"
         python3 envelopes.py --out "$dest/envelopes"
         diff -rq evidence/envelopes "$dest/envelopes" ;;
    p03) python3 check.py
         python3 experiment.py --out "$dest/data" > "$dest/log"
         cmp data/budget.csv "$dest/data/budget.csv"
         cmp data/sweep.csv "$dest/data/sweep.csv"
         python3 refine.py --out "$dest/data"
         cmp data/refinement.csv "$dest/data/refinement.csv"
         cmp data/perturbation.csv "$dest/data/perturbation.csv" ;;
    p04) python3 check.py
         python3 chord.py "$dest/data" > "$dest/log"
         diff -rq evidence/final "$dest/data"
         python3 chord.py "$dest/adjacent" --budgets 7 9 > "$dest/adjacent.log"
         diff -rq evidence/budget-sensitivity "$dest/adjacent"
         python3 enclose.py "$dest/bounds" > "$dest/bounds.log"
         diff -rq evidence/enclosure "$dest/bounds"
         python3 check_bounds.py "$dest/bounds" ;;
    p05) python3 -m unittest -q
         python3 caption_splice.py export examples/meter.srt examples/highlights.csv "$dest/cut" --duration 10
         cmp examples/expected/edited.srt "$dest/cut/edited.srt"
         cmp examples/expected/provenance.json "$dest/cut/provenance.json"
         python3 caption_splice.py locate examples/meter.srt examples/highlights.csv --at 6.75 > "$dest/locate.json"
         cmp evidence/locate.json "$dest/locate.json"
         ffprobe -v error -select_streams s -show_entries stream=nb_read_packets -count_packets -of csv=p=0 examples/highlights.mkv | rg -x 6 ;;
    p06) python3 -m unittest -q
         python3 wheelmap.py --python 3.12 evidence/sample/atlas*.whl
         code=0; python3 wheelmap.py --python 3.12 evidence/sample/*.whl > "$dest/report" || code=$?
         test "$code" -eq 1
         rg -q '^  hash-mismatch .*calibration.csv' "$dest/report"
         rg -q '^different-content .*shared/units.txt' "$dest/report"
         rg -q '^shared-identical .*shared/license.txt' "$dest/report" ;;
    p07) python3 -m unittest -q
         python3 probe.py
         python3 samledger.py examples/toy.sam > "$dest/toy.json"
         cmp evidence/toy.json "$dest/toy.json"
         code=0
         python3 samledger.py examples/errors.sam > "$dest/errors.json" || code=$?
         test "$code" -eq 1
         cmp evidence/errors.json "$dest/errors.json"
         python3 verify_columns.py > "$dest/columns.json"
         cmp evidence/columns.json "$dest/columns.json"
         python3 measure_compact.py > "$dest/compact.json" ;;
    p08) python3 -m unittest -q
         python3 tariff_fold.py examples/tariff.json examples/fold.csv --output "$dest/fold.json"
         python3 tariff_fold.py examples/tariff.json examples/march.csv > "$dest/march.json"
         cmp evidence/fold.json "$dest/fold.json"
         cmp evidence/march.json "$dest/march.json" ;;
    p09) python3 -m unittest discover -s tests -q
         python3 fugue.py examples/tide-clock.fug "$dest/output.zip"
         cmp examples/tide-clock.zip "$dest/output.zip"
         python3 tests/verify_export.py "$dest/output.zip"
         python3 evidence/workflow.py
         python3 audition.py examples/tide-clock.mid "$dest/take.wav" --soundfont /usr/share/sounds/sf2/TimGM6mb.sf2
         ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels -of csv=p=0 "$dest/take.wav" | rg -x 'pcm_s16le,32000,2' ;;
    p10) python3 tests/probe.py
         node tests/engine.test.js
         node tests/policy.js > "$dest/policy.jsonl"
         cmp evidence/policy.jsonl "$dest/policy.jsonl"
         # The published demo builder and capture script write inside their project.
         cp -R . "$dest/game"
         node "$dest/game/demo/build.js" > "$dest/demo-results.json"
         cmp demo/campaign.json "$dest/game/demo/campaign.json"
         cmp evidence/demo-results.json "$dest/demo-results.json"
         python3 "$dest/game/tests/capture.py" final
         python3 tests/campaign.py
         python3 tests/offline.py
         sha256sum -c evidence/final.sha256 ;;
    p11) node tests/probe.cjs
         node tests/engine.cjs
         python3 tests/browser.py "$dest/browser"
         XDG_CONFIG_HOME="$dest/config" python3 tests/films.py
         sha256sum -c evidence/final/sha256.txt ;;
    p12) python3 -m unittest -q
         python3 unifytrace.py examples/compose.eq > "$dest/compose.json"
         python3 verify.py examples/compose.eq "$dest/compose.json"
         code=0; python3 unifytrace.py examples/cycle.eq > "$dest/cycle.json" || code=$?
         test "$code" -eq 1
         python3 verify.py examples/cycle.eq "$dest/cycle.json" ;;
    p13) python3 -m unittest discover -s tests -q
         python3 parcel_vote.py count examples/ers22.json -o "$dest/ers22.json"
         python3 parcel_vote.py verify examples/ers22.json "$dest/ers22.json"
         code=0; python3 parcel_vote.py count examples/garden.json --max-states 2 -o "$dest/partial.json" || code=$?
         test "$code" -eq 3
         python3 parcel_vote.py verify examples/garden.json "$dest/partial.json" ;;
    p14) python3 -m unittest -q
         python3 spoolplan.py compile examples/four-cues.tsv examples/four-cues.wav "$dest/delivery" > "$dest/build.json"
         cmp evidence/v3.json "$dest/build.json"
         python3 spoolplan.py audit examples/four-cues.tsv examples/four-cues.wav "$dest/delivery" > "$dest/audit.json"
         cmp evidence/v3.json "$dest/audit.json" ;;
    p15) python3 -m unittest discover -s tests -q
         python3 cellar.py roundtrip examples/fibonacci.cell '[0,1]' > "$dest/roundtrip.json"
         python3 -c 'import json,sys; data=json.load(open(sys.argv[1])); assert data["output"]==[21,34] and data["recovered"]==[0,1]' "$dest/roundtrip.json" ;;
    p16) python3 -m unittest discover -s tests -q
         python3 orbitcover.py compile examples/tidal-gate.json --out "$dest/tide"
         diff -rq examples/tidal-gate "$dest/tide"
         python3 orbitcover.py audit "$dest/tide" > "$dest/tide.json"
         cmp evidence/v3-tide.json "$dest/tide.json"
         python3 orbitcover.py compile examples/long-gallery.json --out "$dest/gallery"
         diff -rq examples/long-gallery "$dest/gallery"
         python3 orbitcover.py audit "$dest/gallery" > "$dest/gallery.json"
         cmp evidence/v3-gallery.json "$dest/gallery.json" ;;
    *) echo "Unknown project: $slot" >&2; exit 2 ;;
  esac
  echo "$slot PASS"
done
