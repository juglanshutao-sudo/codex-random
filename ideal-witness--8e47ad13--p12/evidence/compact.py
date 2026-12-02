"""Rebuild the earlier full-basis certificate and compare the reduced encoding."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from witness import FORMAT, ORDER, check, combine, complete, normal_div, problem, prove

print("case\tfull rows\treduced rows\tfull pairs\treduced pairs\tfull bytes\treduced bytes")
for name in ("member","nonmember","sage-lift"):
    data = json.loads((ROOT / "examples" / f"{name}.json").read_text())
    inputs, query = problem(data)
    basis, rows = complete(inputs)
    q, remainder = normal_div(query,basis)
    full = dict(format=FORMAT, order=ORDER,
                basis=[dict(polynomial=str(p), multipliers=list(map(str,row))) for p,row in zip(basis,rows)],
                member=not remainder, remainder=str(remainder),
                multipliers=[str(combine(q,(row[i] for row in rows))) for i in range(len(inputs))])
    reduced = prove(data)
    for cert in (full,reduced):
        check(data,cert)
    a,b = len(full["basis"]),len(reduced["basis"])
    sizes = [len((json.dumps(cert,indent=2)+"\n").encode()) for cert in (full,reduced)]
    print(name,a,b,a*(a-1)//2,b*(b-1)//2,*sizes,sep="\t")
