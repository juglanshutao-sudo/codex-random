#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
python3 -m unittest discover -s tests -v
python3 samples.py "$work/examples"
python3 v0_probe.py "$work/examples" "$work/static.json" > "$work/static.txt"
python3 evaluate.py "$work/examples" "$work/bench"
python3 - "$work" <<'PY'
import json
from pathlib import Path
import sys
import numpy as np
from scipy.io import wavfile
from audio_io import digest

p = Path(sys.argv[1])
assert (p/'examples/manifest.json').read_bytes() == Path('examples/manifest.json').read_bytes()
for path in Path('examples').rglob('*.wav'):
    assert digest(path) == digest(p/path)
def close_tree(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        for k in a: close_tree(a[k],b[k])
    elif isinstance(a,list):
        assert len(a)==len(b)
        for x,y in zip(a,b): close_tree(x,y)
    elif isinstance(a,float):
        np.testing.assert_allclose(a,b,rtol=1e-7,atol=1e-8)
    else:
        assert a==b
for fresh, archived in [('static.json','evidence/v0/static.json'),('bench/metrics.json','evidence/v1/bench/metrics.json')]:
    close_tree(json.loads((p/fresh).read_text()),json.loads(Path(archived).read_text()))
for path in (p/'bench').rglob('*.wav'):
    reference = Path('evidence/v1/bench')/path.relative_to(p/'bench')
    rate, signal = wavfile.read(path)
    ref_rate, original = wavfile.read(reference)
    assert rate == ref_rate
    np.testing.assert_allclose(signal, original, rtol=1e-6, atol=2e-7)
print('PASS: regenerated fixtures, V0/V1 metrics, and every exported waveform match archived evidence.')
PY
python3 study.py "$work/study"
python3 - "$work/study" <<'PY'
from pathlib import Path
import csv
import json
import sys
import numpy as np
from scipy.io import wavfile

fresh = Path(sys.argv[1])
archive = Path('evidence/v3/study')
def obj(base,file):
    return json.loads((base/file).read_text())
assert obj(fresh,'performances.json') == obj(archive,'performances.json')
s = obj(fresh,'summary.json')
assert s['selected_window_centers'] == obj(archive,'summary.json')['selected_window_centers']
assert s['mismatch_hits_worst_wood_snr'] == 6
assert s['ambiguity_hits_worst_wood_snr'] == 1
with (fresh/'measurements.csv').open() as a, (archive/'measurements.csv').open() as b:
    rows = list(csv.DictReader(a))
    fixed = list(csv.DictReader(b))
assert len(rows) == len(fixed) == 18
for x,y in zip(rows,fixed):
    assert [x[k] for k in ('take','block','condition')] == [y[k] for k in ('take','block','condition')]
    np.testing.assert_allclose([float(x[k]) for k in ('wood_snr_db','ambiguity','mismatch')],
                               [float(y[k]) for k in ('wood_snr_db','ambiguity','mismatch')],rtol=1e-6,atol=1e-8)
for path in fresh.rglob('*.wav'):
    rate,signal = wavfile.read(path)
    ref_rate,ref = wavfile.read(archive/path.relative_to(fresh))
    assert ref_rate == rate == 12000
    np.testing.assert_allclose(signal,ref,atol=2e-7 if signal.dtype.kind=='f' else 1,rtol=1e-6)
rate,reel = wavfile.read(fresh/'listening-edition.wav')
assert len(reel)==208560 and np.max(abs(reel)) <= 28000
print('PASS: 18 condition blocks, region choices, aligned clips and 17.38-second listening edition reproduced.')
PY
