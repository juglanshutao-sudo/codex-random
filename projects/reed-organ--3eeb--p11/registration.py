"""An ear-training strip: each of the four ranks plays the same four-note phrase."""
import json
from pathlib import Path
import sys

import numpy as np
from organ import Note, RATE, ROOT, render, write_wav


def build(folder):
    stops=json.loads((ROOT/"stops.json").read_text())
    guide=[]
    index=[]
    metrics={}
    for rank in stops:
        phrase=[Note(rank,pitch,on,length,1) for pitch,on,length in
                [(50,0.,.48),(62,.62,.74),(74,1.47,.63),(62,2.20,.78)]]
        sound,_=render(phrase,[dict(start=0,pump=1.)],3.78,stops,641,"rigid")
        guide.append(sound)
        index.append({"rank":rank,"from_seconds":round((len(guide)-1)*3.78,2)})
        # Hann-windowed D4 spectrum; the same note, steady window and fixed
        # pressure permit spectral ratios to be compared independently of gain.
        window=sound[int(.91*RATE):int(1.19*RATE)].mean(axis=1)
        fft=abs(np.fft.rfft(window*np.hanning(len(window))))
        f=np.fft.rfftfreq(len(window),1/RATE)
        fundamental=440*2**((62-69)/12)
        harmonic=[float(fft[abs(f-n*fundamental)<12].max()) for n in range(1,7)]
        metrics[rank]={"d4_harmonics_relative_to_fundamental":[round(v/harmonic[0],4) for v in harmonic]}
    # The synthesized stops must still contrast after identical registration.
    assert metrics["flute"]["d4_harmonics_relative_to_fundamental"][1]<.12
    assert metrics["reed"]["d4_harmonics_relative_to_fundamental"][2]>.7
    assert metrics["principal"]["d4_harmonics_relative_to_fundamental"][1]>.35
    write_wav(folder/"four-ranks.wav",np.concatenate(guide))
    (folder/"rank-readback.json").write_text(json.dumps({"seconds_per_rank":3.78,"guide":index,"spectrum":metrics},indent=2)+"\n")

if __name__=="__main__":
    build(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"evidence")
