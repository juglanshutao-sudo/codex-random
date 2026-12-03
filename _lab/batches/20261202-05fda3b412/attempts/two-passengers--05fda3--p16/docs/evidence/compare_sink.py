"""Check actual FFplay SDL disk sink against the delivered WAVs. Pass the capture directory."""
from pathlib import Path
import sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate

root=Path(__file__).resolve().parents[2]
for label in "AB":
    wav=wavfile.read(root/f"demo/side-{label}.wav")[1]
    raw=np.fromfile(Path(sys.argv[1])/f"ffplay-{label}.raw",dtype="<i2").reshape(-1,2)
    for chan in (0,1):
        ref=wav[:,chan].astype(float)
        sink=raw[:,chan].astype(float)
        lag=int(np.argmax(correlate(sink,ref,mode="full"))-len(ref)+1)
        a=max(0,-lag); b=min(len(ref),len(sink)-lag)
        diff=np.max(np.abs(sink[lag+a:lag+b]-ref[a:b]))
        omitted=np.count_nonzero(ref[:a])+np.count_nonzero(ref[b:])
        print(f"{label} channel {chan} sink frames {len(sink)}, lag {lag}, verified frames {b-a}, max PCM error {diff}, uncovered nonzero samples {omitted}, full scale {np.sum(abs(sink)>=32767)}")
        assert diff==0 and omitted==0 and np.max(abs(sink))>100
