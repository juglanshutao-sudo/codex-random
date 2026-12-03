"""Independent V1 audit by /root/review_literature. Run at the project root."""
import csv
import json
import subprocess
import sys
from decimal import Decimal as D, getcontext

getcontext().prec = 70
rows = list(csv.DictReader(open("demo/boundaries.csv")))
worst = {}
for case in rows:
    chi = D(case["chi"])
    if chi <= 2:
        assert case["grid_status"] == "single" and not case["missed_fraction"]
        continue
    s = (1 - (1 - 2 / chi).sqrt()) / 2
    lo, hi = D("1e-25"), s
    for _ in range(180):
        b = (lo + hi) / 2
        if (b / (1-b)).ln() + chi * (1-2*b) > 0:
            hi = b
        else:
            lo = b
    fraction = 2 * (s-b) / (1-2*b)
    assert abs(fraction-D(case["missed_fraction"])) < D("1e-12")
    err = abs(b-D(case["grid_left"]))
    n = int(case["nodes"])
    worst[n] = max(worst.get(n,0),err)
    if chi == D("2.5") and n == 51:
        print("b =",b,"missed fraction =",fraction)
        for xtext in ["0.14479410825606473","0.14479410825606487"]:
            x = D.from_float(float(xtext))
            def free(v):
                return v*v.ln()+(1-v)*(1-v).ln()+chi*v*(1-v)
            true_gain = free(x)-free(b) if x>b else D(0)
            print(xtext, "inside",x>b,"expected gain",true_gain)
            result = json.loads(subprocess.check_output([sys.executable,"phase.py","query","--chi","2.5","--nodes","51","--bulk",xtext]))
            print("observed",result["continuous"]["phases"],result["continuous"]["gain"])
print("rows",len(rows),"max errors",{n:float(v) for n,v in worst.items()})
