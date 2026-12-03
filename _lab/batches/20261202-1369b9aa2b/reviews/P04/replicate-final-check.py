"""Check cycle certificates against SymPy and a fractional mixed-stream cost."""
from fractions import Fraction
from pathlib import Path
from random import Random
from collections import Counter
import json
import subprocess
import sys
from sympy import factorint, n_order

rng = Random(2026120304)
queries = [dict(base=rng.randrange(2,37),num=rng.randint(-1000000,1000000),
                den=rng.choice([-1,1])*rng.randint(1,6000)) for i in range(180)]
queries.extend([dict(base=12,num=1,den=2**8*3**3),dict(base=17,num=0,den=-99991),
                dict(base=36,num=-10**18,den=99991)])
def run(q):
    return json.loads(subprocess.check_output([sys.executable, "orbit.py","-"],input=json.dumps(q),text=True))
for row in run(queries)["rows"]:
    q = row["query"]
    f = Fraction(q["num"],q["den"])
    d,b= f.denominator,q["base"]
    powers = dict(factorint(d))
    prefix = 0
    for p,e in factorint(b).items():
        t = powers.pop(p,0)
        prefix=max(prefix,(t+e-1)//e)
    m = 1
    for p,e in powers.items():
        m *= p**e
    period = 0 if m==1 else int(n_order(b,m))
    c = row["certificate"]
    assert (row["prefix"],row["period"],c["m"]) == (prefix,period,m)
    assert c["entry"] == abs(f.numerator)*pow(b,prefix,d)%d == c["return"]
    assert all(pow(b,period//p,m)==v and v!=1 for p,v in c["proper_powers"])
print("SymPy 1.14.0: all",len(queries),"shape/certificate checks passed.")
queries = json.loads(Path("examples/mixed.json").read_text())
for q in [queries, queries[::-1], rng.sample(queries,len(queries))]:
    results = run(q)
    totals = results["total_by_event"]
    def difference(w):
        return sum((v*(w if k=="trial_mod" else 1))*(1 if arm=="order" else -1)
                   for arm in ("order","walk") for k,v in totals[arm].items())
    root=Fraction(1615,123)
    assert difference(root)==0 and difference(root-Fraction(1,123))==-1 and difference(root+Fraction(1,123))==1
print("Three stream orders tied exactly at 1615/123; one step (1/123) below and above gave -1 and +1 event.")
