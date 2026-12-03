"""Replay shipped audio and characterize matched timing policies on the same cues."""
import json
from pathlib import Path
import hashlib

import numpy as np
from scipy.io import wavfile

from planner import solve


def metrics():
    base=Path(__file__).parent
    def score(name):
        return json.loads((base/'scores'/(name+'.json')).read_text())
    policies=[]
    for name,reach in [('pinned',0),('tight',0),('tight',250),('night',0),('night',250),('seated',250),('seated',500)]:
        s=score(name)
        r=solve(s,travel=reach)
        data=dict(score=name, reach_ms_per_cell=reach, result=r['status'])
        if r['status']=='feasible':
            rows={q['id']:q for q in r['schedule']}
            data['bell_hit']=rows['10']['hit']
            tr=r['rehearsal']['transitions']
            data['moving_zero_spares']=[[t['previous'],t['cue'],t['hand']] for t in tr if t['cells'] and t['spare']==0]
            data['alternatives_fixed_neighbours']=r['rehearsal']['fixed_neighbour_windows']
        else:
            for k in ('cues','interval','closest_travel_pair','pair_failures'):
                if k in r['certificate']:
                    data[k]=r['certificate'][k]
        policies.append(data)
    audio=base/'demo/rehearsal.wav'
    rate,y=wavfile.read(audio)
    waveform=y.astype(float)/32768
    traces=[]
    for onset in (8.5,18.25,46.75):
        i=round(onset*rate); frame=waveform[i:i+round(.22*rate)].mean(axis=1)
        spectrum=abs(np.fft.rfft(frame*np.hanning(len(frame))))
        freq=np.fft.rfftfreq(len(frame),1/rate)
        traces.append(dict(onset_s=onset,first_strike_peak_bin_hz=round(float(freq[np.argmax(spectrum)]),2)))
    return dict(policies=policies, audio=dict(sha256=hashlib.sha256(audio.read_bytes()).hexdigest(),
                rate=rate,channels=y.shape[1],duration_s=len(y)/rate,peak_pcm=int(abs(waveform).max()*32768),
                rms_dbfs=round(float(20*np.log10(np.sqrt(np.mean(waveform**2)))),2),
                blackout_nonzero_samples=int(np.count_nonzero(y[round(42.5*rate):round(46.75*rate)])),
                motif=traces))


if __name__=='__main__':
    print(json.dumps(metrics(),indent=2))
