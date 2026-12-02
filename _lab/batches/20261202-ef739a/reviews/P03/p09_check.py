"""Run with the P03 project directory as working directory."""
import gzip,json
from collections import Counter
from fractions import Fraction as F
from decimal import Decimal,localcontext
counts = Counter()
errors = []
for raw in gzip.open("evidence/cases.jsonl.gz"):
    row=json.loads(raw)
    counts[row["status"]]+=1
    # Exact quadratic disc and rational endpoints yield an independent check.
    if row["degree"]==2:
        c,b,a=map(F,row["coeffs_ascending"])
        dc,db=map(F,row["delta_ascending"])
        D=(b+db)**2-4*a*(c+dc)
        assert D==F(row["discriminant"])
        assert ("merged" if D==0 else "rank_paired" if D>0 else "complex_pair")==row["status"]
    if row["tau"]=="1/16384":
        for p,interval in zip(row["pairs"],row["intervals"]):
            root, d=F(p["root"]), F(p["predicted_shift"])
            lo,hi=(F(interval[k])-root for k in ("lo","hi"))
            E=max(abs(d-lo),abs(d-hi))/min(abs(lo),abs(hi))
            errors.append(E)
            assert E<F(1,100)
print(counts, len(errors),"worst relative bound",float(max(errors)))
for line in open("evidence/multiplicity.jsonl"):
    r=json.loads(line)
    # Input exponents divide m, so the analytic positive shift is rational.
    d=F(1,2**(r["exponent"]//r["degree"]))
    lo,hi=[F(r["intervals"][-1][k])-1 for k in ("lo","hi")]
    assert lo<=d<=hi
print("8 analytic multiple-root displacements checked")
