"""Read the WAVs off disk and evaluate output/rhythm and source continuity."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile


def report(target_path, render):
    rate,t = wavfile.read(target_path)
    sr,y = wavfile.read(render/'mosaic.wav')
    assert (sr, len(y)) == (rate,len(t))
    t = t.astype(float)/32768
    y = y.astype(float)/32768
    score=json.loads((render/'score.json').read_text())
    hop=round(rate*.01)
    def envelope(x):
        x=x[:len(x)//hop*hop].reshape(-1,hop)
        return np.sqrt(np.mean(x*x,axis=1))
    a,b=envelope(t),envelope(y)
    silent=(a == 0)
    events=score['events']
    adjacent=0
    repeated=0
    pairs=0
    usage={}
    for e in events:
        j=e['source']
        if j is not None:
            name=score['sources'][j]['name']
            usage[name]=usage.get(name,0)+1
    for e,f in zip(events,events[1:]):
        if e['source'] is None or f['source'] is None:
            continue
        pairs+=1
        if e['source']==f['source']:
            delta=f['from']-e['from']
            adjacent+=delta == score['hop']
            repeated+=delta == 0
    return dict(frames=len(y),sample_rate=sr,peak=round(np.abs(y).max(),6),
                rms_10ms_correlation=round(float(np.corrcoef(a,b)[0,1]),5),
                silent_bin_rms=round(float(np.sqrt(np.mean(b[silent]**2))),7),
                adjacent_pairs=adjacent,repeated_pairs=repeated,active_pairs=pairs,
                source_counts=usage)

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('target',type=Path)
    parser.add_argument('renders',nargs='+',type=Path)
    args=parser.parse_args()
    for render in args.renders:
        print(render.name, json.dumps(report(args.target,render),sort_keys=True))
