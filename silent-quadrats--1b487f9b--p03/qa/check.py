"""Regression: independent raw-history likelihood and exact data checks."""
import csv
import itertools
import math
import random
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from quadrats import fit, loglik, read_histories, summarize


def example(name,first=None):
    return summarize(read_histories(ROOT/"examples"/(name+".csv"),first))


def near(x,y,eps=1e-8):
    assert abs(x-y)<eps,(x,y)


def raw(rows,x,y):
    terms=[]
    for h,n in rows.items():
        observed=h.replace(".","")
        prob=x*math.prod(y if s=="1" else 1-y for s in observed)
        if "1" not in h:
            prob+=1-x
        if not prob:
            return -math.inf
        terms.append(n*math.log(prob))
    return sum(terms)


for name,true_psi,true_p in [("two_A",.4,.6),("two_B",.8,.3)]:
    a=fit(example(name))
    near(a["psi"],true_psi)
    near(a["p"],true_p)
    s=example(name,1)
    assert fit(s)["status"]=="one_visit_ridge"
    near(loglik(s,.4,.6),loglik(s,.8,.3))
assert example("two_A").seen==example("same_seen_more_repeats").seen
assert fit(example("two_A"))["p"] < fit(example("same_seen_more_repeats"))["p"]
zero=example("all_zero")
for j in range(21):
    assert loglik(zero,0,j/20)==loglik(zero,j/20,0)==0
assert fit(zero)["psi"] is None
a=fit(example("perfect"))
near(a["psi"],.4)
assert a["p"]==1.
assert fit(summarize({"1":5}))["psi"]==1.
near(fit(summarize({"0":1,"1":3}))["ll"],math.log(.25)+3*math.log(.75))
# Exact independence at p=.3 and equal-T neighbors on both sides.
center = fit(example("exact_boundary"))
assert center["status"] == "boundary" and center["psi"] == 1.0,center
near(center["p"],.3)
inside = fit(summarize({"00":50,"01":20,"10":20,"11":10}))
assert inside["status"] == "interior" and inside["psi"] < 1
outside = fit(summarize({"00":48,"01":22,"10":22,"11":8}))
assert outside["status"] == "boundary" and outside["psi"] == 1
# A one-station difference in a large artificial census rules out arbitrary tolerances.
scale = 10**9
nearby = {"00":49*scale+1,"01":21*scale-1,"10":21*scale-1,"11":9*scale+1}
assert fit(summarize(nearby))["status"] == "interior"
print("PASS  评审的精确 ψ=1 等号及相邻内部、外部样本")
rng=random.Random(672)
cases=[{"01.":4,"1.0":5,".00":9},{"000":99,"001":1},{"11":4,"10":2},{"0":3},{"111":2,"000":7}]
for k in (2,3):
    for _ in range(12):
        rows={''.join(s):rng.randint(1,12) for s in itertools.product("01",repeat=k)}
        cases.append(rows)
for rows in cases:
    s=summarize(rows)
    a=fit(s)
    for i,j in itertools.product(range(21),repeat=2):
        x,y=i/20,j/20
        obs=raw(rows,x,y)
        calc=loglik(s,x,y)
        assert obs == calc or abs(obs-calc)<1e-8
        assert obs<=a["ll"]+1e-8
    if a["psi"] is not None:
        near(raw(rows,a["psi"],a["p"]),a["ll"])
def reject(path,extra=()):
    c=subprocess.run([sys.executable,"-B",str(ROOT/"quadrats.py"),str(path),*extra],capture_output=True,text=True)
    assert c.returncode==2 and "错误" in c.stderr and "Traceback" not in c.stderr,c
reject(ROOT/"examples/bad.csv")
for drop in ("0","-2","inf","nan"):
    reject(ROOT/"examples/two_A.csv",["--drop",drop])
reject(ROOT/"examples/two_A.csv",["--first","3"])
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/"survey.csv"
    path.write_text("history,count\n.1,2\n10,1\n")
    c=subprocess.run([sys.executable,"-B",str(ROOT/"quadrats.py"),str(path),"--first","1"],capture_output=True,text=True)
    assert c.returncode==2 and "前 1 个计划访问位置内 2 个站点全缺访" in c.stderr
    for bad in ("history,count\n0.,4\n11,2\n","history,count\n..,2\n","history,count\n","history,count\n01,0\n"):
        path.write_text(bad)
        reject(path)
print(f"PASS  理论对照、脊、边界、缺访、坏输入；{len(cases)} 组 × 441 格独立逐历史复核。")
