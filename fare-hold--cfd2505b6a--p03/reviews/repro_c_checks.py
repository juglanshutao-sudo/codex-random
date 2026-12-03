"""Independent review C. Settle seats using expanded equally likely demand outcomes."""
import csv
import json
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from itertools import product
from pathlib import Path


def expected(capacity, low, demands, hold):
    return F(sum(low*(capacity-hold)+10*min(high,hold) for high in demands),len(demands))


def table(name):
    with Path("evidence", name+".csv").open() as f:
        return list(csv.DictReader(f))


def main():
    families = {"point":[4],"burst":[0,8],"binomial":[sum(x) for x in product((0,1),repeat=8)]}
    shape = table("shape_grid")
    for r in shape:
        c,price=int(r["capacity"]),int(r["low"])
        money=lambda family:[expected(c,price,families[family],q) for q in range(c+1)]
        f,t=money(r["forecast"]),money(r["truth"])
        h=f.index(max(f))
        assert h==int(r["forecast_pooled_hold"]) and t[h]==F(r["forecast_pooled_revenue"])
        assert max(t)-t[h]==F(r["forecast_regret"])
    signals=table("signal_grid")
    for r in signals:
        af,at=F(r["forecast_accuracy"]),F(r["truth_accuracy"])
        def quiet_busy(a):
            return [[(8-q)*4+10*q*p for q in range(9)] for p in (1-a,a)]
        fit,true=quiet_busy(af),quiet_busy(at)
        hs=[curve.index(max(curve)) for curve in fit]
        fixed=max((a+b)/2 for a,b in zip(*true))
        conditioned=sum(map(max,true))/2
        fitted=sum(curve[h] for curve,h in zip(true,hs))/2
        assert [int(r["hold_quiet"]),int(r["hold_busy"])]==hs
        assert [F(r[k]) for k in ("fitted_revenue","best_fixed","best_conditioned","information","cost","net")]==[
            fitted,fixed,conditioned,conditioned-fixed,conditioned-fitted,fitted-fixed]
    print("Reconstructed revenues",len(shape),len(signals))
    duplicate='{"capacity":8,"low":6,"high":10,"states":[{"name":"one","mass":1,"forecast":{"0":1,"8":9,"8":1},"truth":{"8":1}}]}'
    with tempfile.TemporaryDirectory() as tmp:
        for tag, case in (("duplicate",duplicate),("sum",duplicate.replace('"8":9,"8":1','"8":10'))):
            filename=Path(tmp)/"case.json"
            filename.write_text(case)
            p=subprocess.run([sys.executable,"fare_hold.py",str(filename),"--json"],capture_output=True,text=True)
            print("Input handling",tag,p.returncode,
                  json.loads(p.stdout)["policy"]["forecast_conditioned"] if p.returncode==0 else p.stderr.strip())


if __name__=="__main__":
    main()
