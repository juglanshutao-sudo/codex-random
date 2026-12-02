"""Export the two closing lines of Rain Listener, then inspect their actual PCM samples."""
from array import array
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import wave

ROOT = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as temp:
    audio = Path(temp) / 'closing.wav'
    args = [sys.executable, 'lantern_meter.py', 'examples/rain-listener.lm',
            '--lines', '3-4', '--count-in', '3', '--wav', str(audio)]
    proc = subprocess.run(args, cwd=ROOT, check=True, capture_output=True, text=True)
    print(proc.stdout)
    with wave.open(str(audio)) as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, 16000)
        data = array('h', f.readframes(f.getnframes()))
if sys.byteorder != 'little':
    data.byteswap()

# Derived by hand from the poem, with a leading accent on the first preparation beat.
parts = [(76, '+--', 'count-in'), (76, '+--+--', 'line 3'), (60, '+|-+', 'line 4')]
elapsed = Fraction()
for bpm, signs, source in parts:
    for mark in signs:
        first = round(elapsed * 16000)
        elapsed += Fraction(60, bpm)
        last = round(elapsed * 16000)
        samples = data[first:last]
        peak = max(map(abs, samples))
        print(source, mark, first, last, 'peak', peak)
        assert peak == {'+': 17019, '-': 7767, '|': 0}[mark]
        if mark != '|':
            assert samples[0] == 0 and samples[1] != 0
        assert not any(samples[640:])
assert len(data) == round(elapsed * 16000)
print('total', len(data), 'frames')
