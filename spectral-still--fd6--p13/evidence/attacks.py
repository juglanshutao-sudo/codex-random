"""Measure retimed short events and the penalty for marking a sustained tone."""
import json
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evidence.measure import RATE, read_wav, score, write_wav
from spectral_still import render


def experiment(directory):
    marker = {"id":"strike","at_s":1, "radius_s":".0125"}
    def trial(name, wave_data, marked, gestures=((4,2),), start=0):
        source = directory/f"{name}.dry.wav"
        output = directory/f"{name}.wet.wav"
        phrase = score(start,*gestures)
        if marked:
            phrase["attacks"] = [marker]
        path = directory/f"{name}.json"
        path.write_text(json.dumps(phrase))
        write_wav(source, wave_data)
        record = render(source,path,output,directory/f"{name}.map.json")
        return read_wav(source), read_wav(output), record

    rows=[]
    for kind in ("impulse", "burst"):
        signal=np.zeros(2*RATE)
        if kind=="impulse":
            signal[RATE]=.7
        else:
            # 3.5 ms decaying, asymmetric impact.
            age=np.arange(56)/RATE
            signal[RATE:RATE+len(age)]=.6*np.exp(-age/.00075)*np.cos(2*np.pi*1027*age)
        for marked in (False, True):
            dry,wet,mapfile=trial(f"{kind}-{marked}",signal,marked)
            reference=np.zeros_like(wet)
            reference[2*RATE:2*RATE+56]=dry[RATE:RATE+56]
            energy=np.cumsum(wet**2)
            first,last=np.searchsorted(energy, [.05*energy[-1], .95*energy[-1]])
            err=np.linalg.norm(wet-reference)/np.linalg.norm(reference)
            rows.append(dict(fixture=kind,marked=marked,peak_frame=int(np.argmax(abs(wet))),
                             central90_ms=float((last-first+1)/RATE*1000),
                             normalized_error=float(err), placements=mapfile.get("attack_placements",[])))
    # A deliberate false-positive annotation: amputating a section of an
    # uninterrupted sinusoid can modulate its envelope near the crossing.
    t=np.arange(2*RATE)/RATE
    constant=.3*np.cos(2*np.pi*438.1*t)
    tone=[]
    for marked in (False,True):
        _,y,_=trial(f"tone-{marked}",constant,marked)
        # Sliding short-time RMS around the scheduled event, normalized to the dry sinusoid RMS.
        ratios=[]
        for s in range(2*RATE-960,2*RATE+961,32):
            ratios.append(float(np.sqrt(np.mean(y[s:s+160]**2))/(.3/np.sqrt(2))))
        tone.append(dict(marked=marked,min_relative_rms=min(ratios),max_relative_rms=max(ratios)))

    x=np.zeros(2*RATE); x[RATE]=.7
    dry,wet,revisit=trial("repeat",x, True,((.5,1),(.25,),(.5,1.5),(1,.5)),start=.5)
    nonzero=np.flatnonzero(wet)
    placement=[p["out_center"] for p in revisit["attack_placements"]]
    checks=dict(impulse_in_one_sample=rows[1]["central90_ms"]==1000/RATE,
                impulse_at_authored_crossing=rows[1]["peak_frame"]==2*RATE,
                protected_burst_lower_error=rows[3]["normalized_error"]<rows[2]["normalized_error"]*.25,
                repeated_forward_and_reverse=placement==[8000,28000] and nonzero.tolist()==placement)
    return dict(events=rows,wrong_marker_on_tone=tone,crossing_centers=placement,checks=checks)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        result=experiment(Path(work))
    print(json.dumps(result,indent=2))
    sys.exit(0 if all(result["checks"].values()) else 1)
