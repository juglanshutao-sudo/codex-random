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
