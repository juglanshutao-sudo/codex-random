"""Independent PCM reconstruction from source WAV and score positions."""
from pathlib import Path
import csv, json, wave
import numpy as np
root=Path(__file__).resolve().parents[1]/"examples"

def read(stem):
    with wave.open(str(root/(stem+".wav"))) as f:
        assert f.getframerate()==32000
        return np.frombuffer(f.readframes(f.getnframes()),"<i2").astype(float)/32767

source=read("wax-syllable")
late=read("afterbeat-hinge")
even=read("open-pendulum")
s=json.loads((root/"afterbeat-hinge.json").read_text())
ticks=np.arange(len(late))*16/len(late)
head=np.interp(ticks,s["timing"],s["positions"])*(len(source)-1)/100
reconstructed=np.interp(head,np.arange(len(source)),source)
distance=np.minimum(np.arange(len(late)),np.arange(len(late))[::-1])
reconstructed*=np.minimum(1,distance/96)
diff=np.max(np.abs(reconstructed-late))
assert diff<2/32767
assert np.argmax(head[:20000])==15000
delta=np.sqrt(np.mean((even[10000:15000]-late[10000:15000])**2))
assert delta>.12
assert np.array_equal(late[20000:],even[20000:])
with (root/"afterbeat-hinge.csv").open() as f: table=list(csv.DictReader(f))
print(f"first turn: old frame 10000 → new frame {np.argmax(head[:20000])}; unchanged 80000 frames")
print(f"counterturn interval RMS difference {delta:.6f}; max reconstructed PCM error {diff:.7f}")
print(f"frames 20000–79999 bit-identical; first beat independently measured RMS {np.sqrt(np.mean(late[:20000]**2)):.6f}")
assert abs(float(table[0]["rms"])-np.sqrt(np.mean(late[:20000]**2)))<2e-5
