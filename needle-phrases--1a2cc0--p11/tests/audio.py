"""Re-read real PCM files, prove open/closed, check per-beat analysis independently."""
from pathlib import Path
import csv
import hashlib
import json
import wave
import numpy as np

BASE = Path(__file__).resolve().parents[1] / "examples"

def load(name):
    with wave.open(str(BASE / (name + ".wav"))) as wav:
        assert (wav.getframerate(),wav.getnchannels(),wav.getsampwidth()) == (32000, 1, 2)
        return np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(float) / 32767

source = load("wax-syllable")
assert len(source)==32000 and np.abs(source).max()<.83
open_phrase=load("open-pendulum")
cut_phrase=load("copper-stencil")
for half in range(8):
    a,b = half*10000, (half+1)*10000
    if half%2:
        assert np.max(abs(cut_phrase[a:b])) == 0
        assert np.sqrt(np.mean(open_phrase[a:b]**2))>.04
    else:
        assert np.max(abs(cut_phrase[a+100:b-100]-open_phrase[a+100:b-100])) == 0
# Compare reverse readback to the actual source PCM, avoiding each 3 ms edge.
i=np.arange(10117,19773)
position=(.76 + (.08-.76)*(i/10000-1))*(len(source)-1)
error=np.max(abs(open_phrase[i]-np.interp(position,np.arange(len(source)),source)))
assert error < 2/32767
print("reverse against source max error",round(error,8),"reverse-only fader interior RMS",round(np.sqrt(np.mean(open_phrase[10000:20000]**2)),5),"cut",np.max(abs(cut_phrase[10000:20000])))
hashes=[]
for stem in ("velvet-relay","open-pendulum","copper-stencil"):
    data=load(stem)
    assert len(data)==80000
    digest=hashlib.sha256((BASE/(stem+".wav")).read_bytes()).hexdigest()
    hashes.append(digest)
    silent=[i+1 for i,block in enumerate(np.split(data,16)) if np.max(abs(block))==0]
    print(stem,"frames",len(data),"peak",round(np.max(abs(data)),4),"RMS",round(np.sqrt(np.mean(data**2)),4),"silent sixteenths",silent,"sha256",digest)
    with (BASE/(stem+".csv")).open() as f:
        table=list(csv.DictReader(f))
    score=json.loads((BASE/(stem+".json")).read_text())
    assert len(table)==4
    for b,(block,row) in enumerate(zip(np.split(data,4),table)):
        assert int(row["fader_open_steps"])==score["gates"][4*b:4*b+4].count("1")
        assert abs(np.sqrt(np.mean(block**2))-float(row["rms"]))<2e-5
        n=256;h=np.hanning(n)
        windows=np.pad(block,(0,(-len(block))%n)).reshape(-1,n)
        freqs=np.fft.rfftfreq(n,1/32000)
        power=np.abs(np.fft.rfft(windows*h,axis=1))**2/(n*np.sum(h*h));power[:,1:-1]*=2
        for key,lo,hi in [("band_0_500_rms",0,500),("band_500_2000_rms",500,2000),("band_2000_nyquist_rms",2000,17000)]:
            actual=np.sqrt(power[:,(freqs>=lo)&(freqs<hi)].sum(axis=1).mean())
            assert abs(actual-float(row[key]))<2e-5
assert len(set(hashes))==3
print("four beats × three frequency bands × three phrases agree with NumPy FFT within 2e-5")
