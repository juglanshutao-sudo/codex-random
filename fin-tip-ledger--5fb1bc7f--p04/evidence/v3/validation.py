"""复算预注册几何的连续容差界。用直接双曲函数算热流，二分定位边缘。"""
import csv
import math
import sys
from itertools import product
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from ledger import read_json, scan_case
from tip_band import belongs, tolerance_band
from tip_boundary import TipBoundary


def crosscheck(tol=.01):
    plan = read_json(root/"protocol.json")
    rows = []
    for M,Bi in product(plan["mL"],plan["Bi_side"]):
        c = scan_case(plan["fixture"],M,Bi,1,16)
        model = TipBoundary.from_case(c)
        s = math.sqrt(Bi)
        for method,z in (("adiabatic",0),("corrected", model.u)):
            band = tolerance_band(model,z,tol)
            estimate = math.tanh(M+(s if method=="corrected" else 0))
            def error(rho):
                b = rho*s
                f = (math.sinh(M)+b*math.cosh(M))/(math.cosh(M)+b*math.sinh(M))
                return estimate/f-1
            checks = {}
            for key,target in (("lower",tol),("upper",-tol)):
                if key=="lower" and error(0)<=target:
                    expected = 0.
                elif key=="upper" and estimate*math.tanh(M)-1>=target:
                    expected = None
                else:
                    lo,hi=0.,1.
                    while error(hi)>target:
                        hi*=2
                    for _ in range(60):
                        mid=(lo+hi)/2
                        if error(mid)>target:
                            lo=mid
                        else:
                            hi=mid
                    expected=(lo+hi)/2
                assert (expected is None)==(band[key] is None)
                checks[key+"_bisection"]=expected
                checks[key+"_abs_diff"]=None if expected is None else abs(expected-band[key])
            ratios=(0,.25,.48,.9,.95,1,1.3,4,100)
            matches=sum(belongs(band,x)==(abs(error(x))<=tol) for x in ratios)
            assert matches==len(ratios)
            rows.append(dict(mL=M,Bi_side=Bi,method=method,**band,**checks,matches=matches))
    return rows


if __name__=="__main__":
    rows=crosscheck()
    target=Path(sys.argv[1])
    with target.open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    diffs=[r[key] for r in rows for key in ("lower_abs_diff","upper_abs_diff") if r[key] is not None]
    print("intervals",len(rows),"finite endpoints",len(diffs),"unbounded upper endpoints",2*len(rows)-len(diffs))
    print("maximum absolute endpoint difference",format(max(diffs),".12g"))
    print("point classifications agreed",sum(r["matches"] for r in rows),"/",9*len(rows))
