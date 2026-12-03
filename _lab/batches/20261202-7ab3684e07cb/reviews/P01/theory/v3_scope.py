"""Compare stream results with erasure identifiability of one parity equation."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

for distance in [6, 30, 35, 90]:
    with TemporaryDirectory() as temp:
        dest=Path(temp)/"output"
        subprocess.run([sys.executable,"-B","loom.py","stream",str(dest),"--distance",str(distance)],capture_output=True,check=True)
        cfg=json.loads((dest/"stream-design.json").read_text())
        g,k,w,p=(cfg[z] for z in ("groups","depth","width","period"))
        rows=list(csv.DictReader((dest/"stream-phases.csv").open()))
        verified=0
        for row in rows:
            if row["layout"]!="round_robin": continue
            phase=int(row["phase"])
            lost={t for s in (phase,phase+distance) for t in range(s,s+w)}
            by={}
            for t in lost:
                frame,j=divmod(t,p)
                key=(frame,j%g)
                data,parity=by.get(key,(0,False))
                by[key]=data+(j<g*k),parity or j>=g*k
            expected=sum(n for n,parity in by.values() if n>=2 or parity)
            assert expected==int(row["unknown"])
            verified+=1
        print("distance",distance,"all frame phases",verified,"matched")
