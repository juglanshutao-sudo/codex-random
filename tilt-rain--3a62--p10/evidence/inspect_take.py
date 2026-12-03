"""Print measured movement counts and stereo levels for a rendered take."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from listening import movements
from tube import read_ledger

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("take", type=Path)
args = parser.parse_args()
score = json.loads((args.take/"score.json").read_text(encoding="utf-8"))
meta, hits = read_ledger(args.take/"contacts.tsv")
mix = next(args.take.glob("suite.*"))
raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(mix),"-f","s16le","-"])
pcm = np.frombuffer(raw, dtype="<i2").reshape(-1,2)/32768
rate = meta["rate"]
rows = movements(score)
print(score.get("title", "Untitled tilt score"))
print("movement | contacts | events/s | RMS L / R (dBFS)")
for i,row in enumerate(rows):
    a = row["at"]
    b = rows[i+1]["at"] if i+1 < len(rows) else score["duration"]
    n = sum(a <= h[0]/rate < b for h in hits)
    clip = pcm[round(a*rate):round(b*rate)]
    rms = np.mean(clip**2,axis=0) if len(clip) else np.zeros(2)
    db = [f"{10*np.log10(v):.1f}" if v else "−∞" for v in rms]
    print(f"{row['title']} ({a:g}–{b:g} s) | {n} | {n/(b-a):.2f} | {' / '.join(db)}")
print("L/R correlation:", round(np.corrcoef(pcm.T)[0,1],4) if np.all(pcm.std(axis=0)) else "undefined")
