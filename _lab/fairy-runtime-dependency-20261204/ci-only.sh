#!/usr/bin/env bash
# CI-only, not a production workflow. Run after dependency preflight.
set -Eeuo pipefail
pin=2cb25abb990d5c673b575d37a2c48078cc350a00
kind=${1:?reverse-leaf, powder, kepler or label-weave}
repo=$(realpath "${2:?checkout directory}")
out=$(realpath -m "${3:?new artifact directory}")
test ! -e "$out" || { echo "Choose a new output directory" >&2; exit 2; }
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
case "$kind" in
  reverse-leaf) project=reverse-leaf--7e32a9--p14 ;;
  powder) project=powder-witness--c42c47--p05 ;;
  kepler) project=kepler-18-observatory ;;
  label-weave) project=label-weave--7e32a9--p07 ;;
  *) echo "Unrecognized project" >&2; exit 2 ;;
esac
test "$(git -C "$repo" rev-parse "$pin^{commit}")" = "$pin"
git -C "$repo" ls-tree "$pin" -- "$project" | tee "$out/project-tree.txt"
git -C "$repo" archive "$pin" -- "$project" | tar -x -C "$work"
cd "$work/$project"
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off
{
  echo "snapshot=$pin project=$project kind=$kind"
  case "$kind" in
  reverse-leaf)
    go version
    go test -v ./...
    go vet ./...
    go build -o "$work/reverse-leaf" .
    {
      echo state
      echo "step 9"
      printf '%s\n' step step step step step
      printf '%s\n' back back back back back back
      echo "step 0"
      printf '%s\n' step step step step branches
      printf 'branch 1 %s\nsave %s\nquit\n' "$out/old.json" "$out/current.json"
    } | "$work/reverse-leaf" program examples/fork.json >"$out/interactive.txt"
    printf '%s\n' state quit | "$work/reverse-leaf" log "$out/current.json" >"$out/current-reopened.jsonl"
    printf '%s\n' state step step step step step step quit | "$work/reverse-leaf" log "$out/old.json" >"$out/old-reopened.jsonl"
    python3 -B - "$out" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
log=(p/'interactive.txt').read_text()
states=[json.loads(s) for s in log.splitlines() if s.startswith('{')]
assert any(s['output']==[12] and s['cursor']==6 for s in states)
assert states[-1]['halted'] and states[-1]['output']==[0]
assert 'branches: 1' in log
cur=json.loads((p/'current-reopened.jsonl').read_text().splitlines()[0])
assert cur['halted'] and cur['output']==[0] and cur['cursor']==5
old=[json.loads(s) for s in (p/'old-reopened.jsonl').read_text().splitlines()]
assert old[0]['cursor']==0 and old[0]['tip']==6
assert old[-1]['output']==[12] and old[-1]['cursor']==6
print('CLI [12]→rewind→[0] and both exported histories reopened.')
PY
    ;;
  powder)
    python -B -c 'import gemmi,numpy,matplotlib; print(gemmi.__version__,numpy.__version__,matplotlib.__version__)'
    fc-match -f '%{family}\n' 'Noto Sans CJK SC' | grep 'Noto Sans CJK'
    echo '40df5bee29bb6a2278459753a531b4dc  examples/Calcite.dat' | md5sum -c -
    python -B powder.py examples/review.json "$work/fresh"
    python -B powder.py "$work/fresh/session.json" "$work/replay"
    python -B powder.py "$work/fresh/session.json" "$work/wider" --tolerance 0.25
    for f in peaks.csv reflections.csv outside.csv summary.json sensitivity-pairs.csv sensitivity-peaks.csv; do
      cmp "$work/fresh/$f" "$work/replay/$f"
    done
    python -B v0.py
    python -B verify.py
    python -B verify_revision.py
    cp -r "$work/fresh" "$work/wider" "$out/"
    ;;
  kepler)
    python -B -c 'import astropy,numpy,scipy,PIL; print(astropy.__version__,numpy.__version__,scipy.__version__,PIL.__version__)'
    python -B - <<'PY'
import hashlib,json
from pathlib import Path
h=lambda b:hashlib.sha256(b).hexdigest()
root=Path('data')
meta=json.loads((root/'manifest.json').read_text())
files=meta['files']
assert meta['kic']==8644288 and len(files)==18 and [r['quarter'] for r in files]==list(range(18))
for row in files:
    data=(root/row['filename']).read_bytes()
    assert data.startswith(b'SIMPLE  =') and len(data)==row['bytes'] and h(data)==row['sha256'],row
pixel=json.loads(Path('pixel_stamp.json').read_text())
raw=Path(pixel['original_fits']).read_bytes()
assert raw[:2]==bytes((31,139)) and h(raw)==pixel['sha256_compressed']
print('18 light-curve FITS + 1 compressed target-pixel FITS verified before any analyzer runs.')
PY
    mkdir "$work/reference"
    cp results.json timing.json pixel_stamp.json "$work/reference/"
    python -B analyze.py --data data --output results.json
    python -B timing.py
    python -B pixel_stamp.py
    python -B build_report.py
    python -B - "$work/reference" <<'PY'
import json,math,sys
from pathlib import Path
p=Path(sys.argv[1]); read=lambda where,name:json.loads((where/(name+'.json')).read_text())
r=read(Path.cwd(),'results'); base=read(p,'results')
assert r['summary']['cadences']==base['summary']['cadences']==59733
assert r['summary']['quarters']==list(range(18)) and len(r['signals'])==3 and len(r['periodograms'])==4
for raw,ref in zip(r['signals'],base['signals']):
    assert raw['id']==ref['id'] and raw['passesChecks']
    assert math.isclose(raw['periodDays'],ref['periodDays'],abs_tol=2e-6)
    assert math.isclose(raw['depthPpm'],ref['depthPpm'],abs_tol=.05)
assert r['residualCandidate']['id']=='S4'
assert math.isclose(r['residualCandidate']['periodDays'],base['residualCandidate']['periodDays'],abs_tol=2e-6)
t=read(Path.cwd(),'timing'); base=read(p,'timing')
for key,n in [('c',126),('d',54)]:
    obs,ref=t['series'][key],base['series'][key]
    assert obs['n_accepted']==len(obs['events'])==n
    assert math.isclose(obs['period_d'],ref['period_d'],abs_tol=2e-6)
    assert math.isclose(t['oscillation']['series'][key]['best_period_days'],base['oscillation']['series'][key]['best_period_days'],abs_tol=.02)
pixel=read(Path.cwd(),'pixel_stamp'); base=read(p,'pixel_stamp')
assert (pixel['width'],pixel['height'],pixel['n_used'])==(6,5,1456)
for k in ('sha256_compressed','matrix','n_finite_per_pixel','sap_aperture_mask'):
    assert pixel[k]==base[k],k
assert Path('kepler-18.html').stat().st_size>1_000_000
print('Compared retained cadences, detections/periods/depths, fourth candidate, TTV counts/periods and pixel values to archived outputs.')
PY
    cp results.json timing.json pixel_stamp.json kepler-18.html "$out/"
    ;;
  label-weave)
    node --version
    python -B -c 'import parselmouth; print(parselmouth.__version__,parselmouth.PRAAT_VERSION)'
    node --test model.test.cjs
    python -B refcheck.py
    cp evidence/example.TextGrid "$out/reopened-archived-fixture.TextGrid"
    ;;
  esac
} 2>&1 | tee "$out/run.log"
