"""Decode the delivered piece and identify its strongest local spectral peak four times."""
from pathlib import Path
import json
import wave
import numpy as np

path=Path(__file__).resolve().parents[1]/'samples'/'through-draft.wav'
with wave.open(str(path)) as f:
    rate=f.getframerate()
    pcm=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2)/32768
results=[]
for t,midi in [(2.5,50),(5.0,57),(9.4,53),(12.85,60)]:
    n=rate//2
    segment=pcm[round((t-.25)*rate):][:n].mean(axis=1)
    y=np.abs(np.fft.rfft(np.hanning(n)*segment))
    freq=float(np.fft.rfftfreq(n,1/rate)[np.argmax(y)])
    base=440*2**((midi-69)/12)
    multiple=round(freq/base)
    assert 2<=multiple<=5 and abs(freq/base-multiple)<.04
    results.append(dict(center_seconds=t,base_hz=base,peak_hz=freq,partial=multiple))
print(json.dumps(results,indent=2))
