"""Run from the project directory, optionally specifying another snapshot."""
import csv
import itertools
import json
import subprocess
import sys
from fractions import Fraction as F
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

project=Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
sys.path.insert(0,str(project))
from null_grid import reference
from calibration import Stratum
with TemporaryDirectory() as temp:
    work=Path(temp)
    def run(name,rows,edges):
        f=work/(name+".csv")
        with f.open("w") as stream:
            w=csv.writer(stream)
            w.writerow(["p","n","events"])
            w.writerows(rows)
        path=work/name
        subprocess.run([sys.executable,"-B",project/"run.py",f,"--edges",edges,"--out",path],
                       check=True,capture_output=True)
        scores=json.loads((path/"summary.json").read_text())["scores"]
        heading=ElementTree.parse(path/"reliability.svg").getroot().find("{*}text").text
        print(name,scores,"visible SVG heading:",heading)
        return scores
    control=run("zero",[(0,3,0),("1/2",2,1),(1,3,3)],"0,1")
    assert all(F(control[k])==0 for k in ("fine","coarse","cancelled"))
    rows=[(0,2,1),("1/4",2,2),("2/8",2,1),("3/4",4,1),(1,2,1)]
    single=run("combined",rows,"0,1")
    refining=run("refinement",rows,"0,1/4,1/2,3/4,1")
    assert F(single["cancelled"])==F(1,2) and F(refining["cancelled"])==0
    assert F(single["brier"])==F(refining["brier"])
    ps=[F(1,4),F(3,4)]
    fine=coarse=F(0)
    for ks in itertools.product(range(3),repeat=2):
        probability=F(1)
        for p,k in zip(ps,ks):
            probability*=comb(2,k)*p**k*(1-p)**(2-k)
        residuals=[k-2*p for k,p in zip(ks,ps)]
        fine+=probability*sum(map(abs,residuals))/4
        coarse+=probability*abs(sum(residuals))/4
    print("exact null means fine, coarse and difference:",fine,coarse,fine-coarse)
    assert fine==reference([Stratum(p,2,0) for p in ps]) and fine>coarse>0
