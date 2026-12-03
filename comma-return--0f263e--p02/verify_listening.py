"""Audit saved PCM audio against note ledgers and measured fundamental peaks."""
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT/'evidence/listening'
manifest = json.loads((AUDIO/'render.json').read_text())
score = json.loads((ROOT/'examples/bc-three.json').read_text())
assert score == manifest['score']
tonic = dict(zip('CDEFGAB', (0, 2, 4, 5, 7, 9, 11)))
size = manifest['chord_frames']
rate = manifest['sample_rate']
report = {}

with tempfile.TemporaryDirectory() as temp:
    subprocess.run([sys.executable,'-B',str(ROOT/'compass.py'),'render',str(ROOT/'examples/bc-three.json'),
                    '--out',temp,'--budget','8'], check=True, stdout=subprocess.DEVNULL)
    for item in ['render.json','adaptive.wav','fixed.wav','adaptive-notes.csv','fixed-notes.csv']:
        assert (Path(temp)/item).read_bytes() == (AUDIO/item).read_bytes()

for mode in ('fixed', 'adaptive'):
    path = AUDIO/(mode+'.wav')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest['modes'][mode]['wav_sha256']
    with wave.open(str(path)) as f:
        assert (f.getsampwidth(), f.getnchannels(), f.getframerate()) == (2, 1, rate)
        assert f.getnframes() == len(score)*size
        samples = np.frombuffer(f.readframes(f.getnframes()), dtype='<i2')
    with (AUDIO/(mode+'-notes.csv')).open() as f:
        spans = [(int(r['midi']), int(r['start_frame']), int(r['end_frame']), float(r['hz']))
                 for r in csv.DictReader(f)]
    errors, measured = [], []
    active_before = set()
    for t, chord in enumerate(score):
        root = (tonic[chord[0]]+int('#' in chord)-int('b' in chord)) % 12
        minor = chord.endswith('m')
        midi = [60+(root+i)%12 for i in (0, 3 if minor else 4, 7)]
        active = [n for n in spans if n[1]<=size*t and n[2]>=size*(t+1)]
        assert sorted(n[0] for n in active)==sorted(midi)
        for n in active:
            if n[0] in active_before:
                assert n[1] < size*t
        active_before = set(midi)
        hz = {n[0]: n[3] for n in active}
        ratios = (1, 6/5 if minor else 5/4, 3/2)
        # Verify the rendered pitches against all just interval targets (octave equivalent).
        for i, j in ((0, 1), (1, 2), (0, 2)):
            interval = ((1200*math.log2(hz[midi[j]]/hz[midi[i]]))%1200)
            errors.append(abs(interval-1200*math.log2(ratios[j]/ratios[i])))
        segment = samples[t*size+400:(t+1)*size-400]
        power = np.abs(np.fft.rfft(segment*np.hanning(len(segment)), n=65536))
        for target in hz.values():
            center = round(target*65536/rate)
            k = center + int(np.argmax(power[center-7:center+8]))-7
            left, middle, right = np.log(power[k-1:k+2])
            shift = .5*(left-right)/(left-2*middle+right)
            estimate = (k+shift)*rate/65536
            measured.append(abs(1200*math.log2(estimate/target)))
    assert abs(max(errors)-manifest['modes'][mode]['worst_cents']) < 1e-8
    assert max(measured)<0.15
    assert 1000 < np.max(np.abs(samples.astype(int))) < 32767
    report[mode] = dict(checked_fundamentals=len(measured), frames=len(samples), attacks=len(spans),
                        largest_measured_pitch_error_cents=max(measured), peak_pcm=int(np.max(np.abs(samples))),
                        worst_ledger_interval_error_cents=max(errors))
print(json.dumps(report, indent=2))
