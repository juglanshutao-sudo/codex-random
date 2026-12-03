"""Measure low/high D energy in the finished stereo recordings for bar 11."""
import json
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt


def measure(folder):
    left, right, stride = 31.8, 34.2, .05
    data = {}
    for name in ("six-berths", "open-tongues"):
        with wave.open(str(folder/(name+".wav"))) as w:
            rate = w.getframerate()
            start = round((left - .8)*rate)
            w.setpos(start)
            raw = np.frombuffer(w.readframes(round((right-left+1.6)*rate)), "<i2")
        stereo = raw.reshape(-1,2) / 32768.
        curves = []
        for hz in (146.832,587.330):
            sos = butter(3, [hz-10, hz+10], btype="bandpass", fs=rate, output="sos")
            bands = sosfiltfilt(sos, stereo, axis=0)
            values = []
            for clock in np.linspace(left,right,round((right-left)/stride)+1):
                mid = round(clock*rate)-start
                energy = np.mean(bands[mid-round(.025*rate):mid+round(.025*rate)]**2)
                values.append(round(float(max(-100,10*np.log10(max(energy,1e-12)))),1))
            curves.append(values)
        data[name] = curves
    obj = dict(start=left,step=stride,curves=data)
    (folder/"levels.js").write_text("window.barLevels="+json.dumps(obj)+";\n")
    return obj


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=Path(__file__).resolve().parent/"album")
    result=measure(parser.parse_args().folder)
    for t in (32.6,33.1,33.6):
        i=round((t-result["start"])/result["step"])
        print(t,{k:[v[0][i],v[1][i]] for k,v in result["curves"].items()})
