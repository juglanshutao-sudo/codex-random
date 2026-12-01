from pathlib import Path
import csv
import subprocess
import sys
import tempfile
import wave
from fractions import Fraction

project=Path(sys.argv[1]).resolve()
def run(*a):
    subprocess.run([sys.executable,"-B",str(project/"phase.py"),*map(str,a)],check=True,capture_output=True)
def read(path):
    with wave.open(str(path),"rb") as f: return f.readframes(f.getnframes())
with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    scores=[project/"examples"/k for k in ["tideline.json","tideline-late.json"]]
    whole=[]
    for i,s in enumerate(scores):
        out=tmp/str(i)
        run("render",s,out)
        whole.append(read(out/"audition.wav"))
    a,b=33,48
    run("compare",*scores,tmp/"ab","--start",a,"--count",b-a)
    pair=read(tmp/"ab/audition-ab.wav")
    tempo=round(Fraction(60000000,112))
    frame=lambda step:(step*32000*tempo+2_000_000)//4_000_000
    lo,hi=frame(a)*4,frame(b)*4
    gap=frame(4)*4
    assert pair==whole[0][lo:hi]+bytes(gap)+whole[1][lo:hi]
    assert whole[0][lo:hi]!=whole[1][lo:hi]
    print(f"A and B PCM exactly equal their independent whole-score slices [{a},{b}), {(hi-lo)//4} frames per side, {gap//4} zero frames between")
    lines=(tmp/"ab/changes.txt").read_text().splitlines()
    changes=[r.split("\t") for r in lines if r.startswith(("A only","B only"))]
    assert {r[1] for r in changes}=={"Porcelain"}
    assert any(int(r[2])<a*120<int(r[3]) for r in changes)
    print("change ledger",len(changes),"note differences, only Porcelain, includes pre-window sustain")
