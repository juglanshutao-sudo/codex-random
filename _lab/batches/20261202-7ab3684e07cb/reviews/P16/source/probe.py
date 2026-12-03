"""Independent CLI checker. Supply frozen project folder; --strict checks source preservation."""
import itertools
import json
from pathlib import Path
from shutil import copy
import subprocess
import sys
from tempfile import TemporaryDirectory

folder = Path(sys.argv[1]).resolve()
def cmd(*args):
    return subprocess.run([sys.executable,"-B",str(folder/"ward.py"),*map(str,args)], text=True, capture_output=True)
case = folder/"examples/02-twin.json"
p = json.loads(case.read_text())
def sorted_row(row, layers):
    for layer in layers:
        for a,b in layer:
            if row[a]>row[b]:
                row[a],row[b]=row[b],row[a]
    return row
counts = []
for a,b in itertools.product(range(3),range(4)):
    first = [p["slots"][k]["choices"][j] for k,j in [("A",a),("B",b)] if j]
    if len({x for pair in first for x in pair}) != 2*len(first):
        continue
    layers = [first,*p["layers"][1:]]
    failed=sum(sorted_row(list(row),layers) != sorted(row) for row in itertools.permutations(range(5)))
    if failed==0:
        counts.append({"A":a,"B":b})
result=json.loads(cmd("solve",case).stdout)
assert result["minimum_choices"] == counts
print("independent all distinct 5! permutations, minimum repairs", counts)
with TemporaryDirectory() as d:
    puzz=Path(d)/"problem.json"
    copy(folder/"examples/01-middle.json",puzz)
    cert=Path(d)/"receipt.json"
    assert cmd("submit",puzz,"0101","M=2","--save",cert).returncode==0
    assert json.loads(cmd("verify",puzz,cert).stdout)["verified"]
    edit=json.loads(cert.read_text());edit["before"][0][0]=1;cert.write_text(json.dumps(edit))
    assert cmd("verify",puzz,cert).returncode==2
    original=puzz.read_bytes()
    attempt=cmd("submit",puzz,"0101","M=2","--save",puzz)
    print("destination equals source: return code",attempt.returncode,"puzzle bytes intact",original==puzz.read_bytes())
    if "--strict" in sys.argv: assert original==puzz.read_bytes() and attempt.returncode!=0
