"""Usage: python check.py <frozen project> <downloaded DTU Blue.pdf>."""
import csv
import hashlib
import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

p, pdf = map(Path, sys.argv[1:])
p = p.resolve()
assert hashlib.sha256(pdf.read_bytes()).hexdigest() == "a48ce806b0e37d027c3558af44566605a9a2f8f6891a3b85c5e7041f767850c8"
source = subprocess.check_output(["pdftotext","-f","60","-l","62","-layout",pdf,"-"],text=True)
def original_line(label):
    line = next(s for s in source.splitlines() if s.lstrip().startswith(label))
    return list(map(float,re.findall(r"-?\d+(?:\.\d+)?",line.split(label,1)[1])))
pressures = original_line("Building Test ")
flows = original_line("Corrected flow,")
assert len(pressures) == len(flows) == 12
def calc(rows):
    x,y=zip(*[(math.log(abs(v-.39)),math.log(q)) for v,q in rows])
    m=statistics.linear_regression(x,y)
    return m.slope,math.exp(m.intercept),math.exp(m.intercept+m.slope*math.log(50)),statistics.correlation(x,y)**2
def run(*args):
    return subprocess.run(["node",str(p/"cli.js"),*args],capture_output=True,text=True)
def payload(path):
    return json.loads(path.read_text())
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    meta=p/"data/dtu-meta.json"
    csv_file=p/"data/dtu-readings.csv"
    with csv_file.open() as f:
        supplied=[(float(r["pressure_pa"]),float(r["flow"])) for r in csv.DictReader(f)]
    assert supplied==list(zip(pressures,flows))
    assert run("import",meta,csv_file,t/"first").returncode==0
    result=payload(t/"first/summary.json")["runs"][0]
    slope,c,q50,r2=calc(supplied)
    for key,expected in zip(["n","c","qRef","r2","ach"],[slope,c,q50,r2,q50*3.6/453.9]):
        assert math.isclose(result[key],expected,rel_tol=1e-11)
    with (t/"first/residuals-1.csv").open() as f:
        rs=list(csv.DictReader(f))
    for i,((pr,flow),row) in enumerate(zip(supplied,rs)):
        predicted=c*abs(pr-.39)**slope
        drop=100*(calc(supplied[:i]+supplied[i+1:])[2]/q50-1)
        assert abs(float(row["residual_pct_of_fit"])-100*(flow/predicted-1))<1e-10
        assert abs(float(row["drop_point_change_qref_pct"])-drop)<1e-10
    print(f"12 published points match DTU p.60. n={slope:.9f}, Cenv={c:.8f}, Q50={q50:.8f}, R2={r2:.9f}; 12 residuals and 12 leave-one-out values verified.")
    assert run("open",t/"first/workspace.json",t/"second").returncode==0
    assert all(a.read_bytes()==(t/"second"/a.name).read_bytes() for a in (t/"first").iterdir())
    bad=t/"bad.csv"
    bad.write_text("pressure_pa,flow\n10,100\n20,130\n")
    error=run("import",meta,bad,t/"rejected")
    assert error.returncode!=0 and not (t/"rejected").exists()
    print("CLI reopen byte-identical. Invalid pressure direction rejected.", error.stderr.strip())
    assert run("open",p/"data/retrofit-demo.json",t/"mixed").returncode==0
    assert len(payload(t/"mixed/workspace.json")["runs"])==2
    retry=run("import",meta,csv_file,t/"mixed")
    stale=(t/"mixed/residuals-2.csv").exists()
    print("Reuse-after-two-runs: exit",retry.returncode,"book runs",len(payload(t/"mixed/workspace.json")["runs"]),"second CSV still present",stale)
    assert retry.returncode==0 and stale
