"""Independent rational discriminant and rounding checks. Run from P03."""
from fractions import Fraction as F
import gzip
import json

def disc(c):
    if len(c)==3:
        d,b,a=c
        return b*b-4*a*d
    d,c,b,a=c
    return b*b*c*c-4*a*c**3-4*b**3*d-27*a*a*d*d+18*a*b*c*d

certs=signs=polys=0
for row in map(json.loads,gzip.open("evidence/cases.jsonl.gz")):
    base=list(map(F,row["coeffs_ascending"]))
    change=list(map(F,row["delta_ascending"]))+[F(0)]
    poly=list(map(F,row["path"]["discriminant_ascending"]))
    roots=list(map(F,row["roots"]))
    assert F(row["nearest_start_spacing"])==min(b-a for a,b in zip(roots,roots[1:]))
    def eval_at(t):
        return disc([a+t*b for a,b in zip(base,change)])
    # Degree at most four. Five identical values determine the polynomial.
    for t in map(F,range(5)):
        assert eval_at(t)==sum(a*t**k for k,a in enumerate(poly))
    polys+=1
    for r in row["path"]["regions"]:
        v=eval_at(F(r["sample_t"]))
        assert v and (1 if v>0 else -1)==r["sign"]
        assert r["real_roots"]==len(roots)-(0 if v>0 else 2)
        signs+=1
    for i,p in enumerate(row["pairs"]):
        x=F(p["root"]); d=F(p["predicted_shift"])
        e=row["intervals"][i]; l,h=F(e["lo"])-x,F(e["hi"])-x
        err=max(abs(l-d),abs(h-d))
        assert F(p["error_upper"])>=err
        assert F(p["relative_error_upper"])>=err/min(abs(l),abs(h))
        certs+=2
print(polys,"path discriminant polynomials,",signs,"region signs and counts,",certs,"conservative exported bounds passed")
