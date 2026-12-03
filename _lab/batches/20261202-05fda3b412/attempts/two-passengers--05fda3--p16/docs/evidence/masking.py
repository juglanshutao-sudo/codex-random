"""Actual dispatch comparison between one footstep and the sum of the other three stems."""
from pathlib import Path
import json
import sys
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"src"))
from render import load_materials,project
s=json.loads((root/"score.json").read_text())
d,_=load_materials(s, root/"materials")
fs=s["sample_rate"]
def db(x):
    return 10*np.log10(np.mean(x*x)) if np.any(x) else -np.inf
for start,end in ((8.44,8.64),(13.01,13.25)):
    t=np.arange(round(start*fs),round(end*fs))/fs
    for label,l in s["listeners"].items():
        stems={e["id"]:project(s,e,l,d[e["id"]],t) for e in s["events"]}
        foot=db(stems.pop("steps")); others=db(sum(stems.values()))
        print(f"{start:.2f}–{end:.2f}s {label}: steps {foot:.2f} dBFS, others {others:.2f} dBFS, steps-over-others {foot-others:+.2f} dB")
