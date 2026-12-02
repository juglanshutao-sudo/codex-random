"""One two-second proof: compare a real hole against a noise replacement."""
from pathlib import Path
import json, wave
import numpy as np

rate = 24000
clock = np.arange(rate*2)/rate
source = np.rint(1800*np.sin(2*np.pi*360*clock)).astype('<i2')
a, b = 20400, 25200
cut = np.zeros_like(source)
cut[:a], cut[b:] = source[:a], source[b:]
noise = np.zeros_like(source)
noise[a:b] = np.random.default_rng(10).integers(-8200, 8201, b-a)
output = Path(__file__).parent
with wave.open(str(output/'v0.wav'), 'wb') as w:
    w.setparams((1,2,rate,0,'NONE','not compressed'))
    w.writeframes((cut+noise).tobytes())
print(json.dumps(dict(gap_frames=[a,b], missing=b-a, cut_nonzero=int(np.count_nonzero(cut[a:b])),
                      dry_nonzero=int(np.count_nonzero(source[a:b])), mask_rms=float(np.std(noise[a:b]))),indent=2))
