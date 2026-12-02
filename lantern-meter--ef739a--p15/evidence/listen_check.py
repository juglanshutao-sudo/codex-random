"""Read the rendered Night Ferry sample, measure peak and onset at selected cues."""
from array import array
from pathlib import Path
import sys
import wave

with wave.open(str(Path(__file__).with_name('night-ferry.wav')), 'rb') as f:
    rate = f.getframerate()
    duration = f.getnframes() / rate
    samples = array('h', f.readframes(f.getnframes()))
if sys.byteorder != 'little':
    samples.byteswap()
print('rate', rate, 'duration', duration, 'frames', len(samples))
for label, time, silent in [('the', 0, False), ('rope', .625, False),
                            ('on', 5, False), ('the', 5.3125, False), ('breath', 8.75, True)]:
    start = round(time * rate)
    segment = samples[start:start + (10000 if silent else 640)]
    peak = max(map(abs, segment))
    first = next((i for i, x in enumerate(segment) if x), None)
    print(f'{time:7.4f}s {label:7} frame={start:7} first_nonzero={first} peak={peak}')
    assert (first, peak) == (None, 0) if silent else first == 1 and peak > 0
assert len(samples) == 220000
