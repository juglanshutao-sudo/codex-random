"""Estimate fundamentals in the actual stereo PCM using rising zero crossings."""
import json
import math
from pathlib import Path
import statistics
import struct
import sys
import wave

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from verify import read_midi

folder = root/'examples'/'performance'
notes, tempo, _ = read_midi(folder/'duet.mid')
with wave.open(str(folder/'duet.wav')) as w:
    rate = w.getframerate()
    lr = list(struct.iter_unpack('<hh', w.readframes(w.getnframes())))

# Undo the known stereo pan, then measure actual oscillation periods independently.
errors = []
for ch, line in enumerate(notes):
    trace = [(.94*l-.47*r if ch == 0 else -.48*l+.93*r) for l,r in lr]
    for pitch, start, end in line:
        lo, hi = [round(t*tempo*rate/(480*1000000)) for t in (start, end)]
        crossings = []
        for t in range(lo + 1 + round(.008*rate), hi - round(.008*rate)):
            a,b = trace[t-1:t+1]
            if a <= 0 < b:
                crossings.append(t-1-a/(b-a))
        assert len(crossings) >= 3
        hz = (len(crossings)-1) * rate / (crossings[-1]-crossings[0])
        cents = 1200 * math.log2(hz / (440*2**((pitch-69)/12)))
        errors.append(abs(cents))
        print(ch+1, pitch, f'{hz:.3f}', f'{cents:+.3f}')
peak = max(abs(x) for item in lr for x in item)
print('notes', len(errors), 'max_cents_error', round(max(errors), 3), 'peak_dbfs', round(20*math.log10(peak/32768),2))
assert max(errors) < 3 and 0 < peak < 32767
