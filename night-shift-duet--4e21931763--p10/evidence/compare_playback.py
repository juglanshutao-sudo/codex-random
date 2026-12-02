"""Compare an ffplay SDL disk sink capture with the distributed MP3."""
import sys
from pathlib import Path
import numpy as np
from scipy.signal import correlate
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from verify import decode

r = np.fromfile(sys.argv[1], '<i2') / 32768
y = decode(ROOT/'recording/night-shift.mp3')
offset = int(np.argmax(correlate(r[:96000],y[:48000],mode='valid',method='fft')))
n = min(len(r)-offset,len(y))
rho = float(np.corrcoef(r[offset:offset+n], y[:n])[0,1])
omitted = float(np.max(np.abs(y[n:]),initial=0))
print(f'sink={len(r)} offset={offset} compared={n} correlation={rho:.9f} '
      f'omitted_tail={len(y)-n} omitted_peak={omitted:.8f}')
if n < len(y)-24000 or rho < .999 or omitted > .0001:
    raise SystemExit('Playback comparison failed')
