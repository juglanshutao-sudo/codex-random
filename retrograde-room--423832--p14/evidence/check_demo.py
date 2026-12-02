"""Check the shipped sample using only the score ledger and an independent JDK reader."""
from array import array
import csv
from fractions import Fraction as Q
from pathlib import Path
import re
import subprocess
import sys
import wave

root = Path(__file__).resolve().parents[1]
folder = root/'demo'
raw = subprocess.check_output(['java', str(root/'tests'/'MidiProbe.java'), str(folder/'voices.mid')], text=True)
header, *data = raw.splitlines()
stats = {k:int(v) for k,v in (cell.split('=') for cell in header.split())}
notes = sorted(tuple(map(int, line.split())) for line in data)
expected = {}
with (folder/'timeline.tsv').open() as stream:
    rows = list(csv.DictReader(stream,delimiter='\t'))
for row in rows:
    start, end = (Q(row[k])*stats['ppq'] for k in ('start_q', 'end_q'))
    assert start.denominator == end.denominator == 1
    for track, part in enumerate(('Shuttle','Reflection','Towline'), 1):
        token = row[part]
        if token == '.' or 'R@' in token: continue
        pitch, source = token.strip('~').split('@')
        m = re.fullmatch(r'([A-G])(#?)(-?\d+)',pitch)
        note = (int(m[3])+1)*12 + dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)[m[1]] + bool(m[2])
        key = (track, track-1, note, source)
        if token.startswith('~'):
            assert expected[key][1] == start
            expected[key][1] = end
        else:
            assert key not in expected
            expected[key] = [start,end]
intervals = sorted((t,c,p,int(a),int(b)) for (t,c,p,_),(a,b) in expected.items())
assert notes == intervals
assert stats == dict(format=1,tracks=4,ppq=480,end=9600)
with wave.open(str(folder/'mix.wav')) as f:
    assert (f.getsampwidth(),f.getnchannels(),f.getframerate()) == (2,2,32000)
    frames = f.getnframes()
    assert frames == round(Q(20*555556*32000,1_000_000))
    samples = array('h',f.readframes(frames))
    if sys.byteorder != 'little': samples.byteswap()
print(header)
print(f'{len(notes)} MIDI note spans match the ledger across {len(rows)} half-open slices.')
for channel in (0,1):
    values = samples[channel::2]
    rms = (sum(v*v for v in values)/frames)**.5
    assert rms > 100 and max(map(abs,values)) < 32767
    print(f'PCM channel {channel+1}: {frames} frames, RMS {rms:.1f}, peak {max(map(abs,values))}')
print('Motion transitions with at least one sounding dyad change:',sum(bool(r['motion']) for r in rows))
