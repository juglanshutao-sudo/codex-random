"""Stdlib verification, with optional independent SciPy check for every candidate."""
import argparse
import csv
import json
import math
import subprocess
import sys
import tempfile
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from experiment import grid, run
from model import Scenario, _exact_near_regrets, cross_scores, solve
from comparison import run as run_comparison

ROOT = Path(__file__).resolve().parent


def near(x,y,atol=3e-11):
    assert math.isclose(float(x),float(y),abs_tol=atol,rel_tol=2e-10), (x,y)


def exact(sizes,p,rho,family="beta"):
    """Exact rising-factorial masses plus enumeration over group totals."""
    def rising(x,n):
        return math.prod(x+i for i in range(n))
    def mass(n,k):
        if rho == 0:
            return comb(n,k)*p**k*(1-p)**(n-k)
        if rho == 1:
            return (1-p if k==0 else 0)+(p if k==n else 0)
        if family == "shared":
            common = (1-p if k==0 else 0) + (p if k==n else 0)
            return rho*common + (1-rho)*comb(n,k)*p**k*(1-p)**(n-k)
        a,b = p*(1-rho)/rho,(1-p)*(1-rho)/rho
        return comb(n,k)*rising(a,k)*rising(b,n-k)/rising(a+b,n)
    blocks = [[mass(n,k) for k in range(n+1)] for n in sizes]
    out = [F(0)]*(sum(sizes)+1)
    for counts in product(*(range(n+1) for n in sizes)):
        out[sum(counts)] += math.prod(g[k] for g,k in zip(blocks,counts))
    return out


def check_edges():
    for p,rho in product([F(0),F(2,3),F(1)],[F(0),F(1,4),F(1)]):
        s = Scenario(capacity=4,low=0,high=8,p=float(p),rho=float(rho),groups=(3,1,4))
        for row in solve(s)["rows"]:
            n = row["bookings"]
            sizes = ([min(n,3)] if n else [])+([1] if n>3 else [])+([n-4] if n>4 else [])
            assert row["sizes"] == sizes
            expected = exact(sizes,p,rho)
            for x,y in zip(row["pmf"],expected,strict=True):
                near(x,y)
            near(row["loss"],sum(m*(max(4-k,0)+5*max(k-4,0)) for k,m in enumerate(expected)))
    tiny = Scenario(capacity=1, low=1, high=2,p=1e-162,rho=0,group=1,empty=0,excess=1e12)
    tiny_result = solve(tiny)
    assert tiny_result["best"] == tiny_result["independent_best"] == [1]
    tail = tiny_result["rows"][1]
    assert Decimal(str(tail["loss"])) == Decimal("1e-312")
    assert Decimal(str(tail["pmf"][2])) == Decimal("1e-324")
    # Below binary64 even after weighting, the decision still distinguishes zero.
    deeper = solve(replace(tiny,p=1e-220))
    assert deeper["best"] == deeper["independent_best"] == [1]
    assert Decimal(str(deeper["rows"][1]["loss"])) == Decimal("1e-428")
    base = Scenario(capacity=2,low=0,high=5,group=1,p=.5,empty=1,excess=1)
    for change,winners in (({},[3,4]),({"empty":0,"excess":0},list(range(6))),
                           ({"p":0},list(range(6))),({"p":1},[2]),({"capacity":0},[0])):
        assert solve(replace(base,**change))["best"]==winners
    assert solve(replace(base,high=0))["full"]["bookings"]==2
    assert solve(replace(base,high=0,capacity=0))["rows"][0]["pmf"]==[1.]
    s=Scenario(capacity=8,low=0,high=20,p=.81,rho=.65,groups=(2,7,3,8))
    a,b=solve(s),solve(replace(s,empty=7,excess=35))
    assert a["best"]==b["best"]
    near(7*a["regret"],b["regret"])
    for change in [dict(p=float("nan")),dict(rho=-1),dict(groups=(1,0)),dict(group=0),
                   dict(excess=float("inf")),dict(low=80),dict(high=201),dict(groups=(2,3))]:
        try:
            replace(s,**change)
        except ValueError:
            continue
        raise AssertionError(change)


def check_grid(reference):
    if reference:
        from research.reference import distribution,loss
    errors = [0.]*4
    count=rows=0
    for s in grid():
        r=solve(s)
        count+=1
        for row in r["rows"]:
            rows+=1
            n,pmf=row["bookings"],row["pmf"]
            assert sum(row["sizes"])==n and len(pmf)==n+1 and min(pmf)>=0
            mean=math.fsum(k*m for k,m in enumerate(pmf))
            variance=math.fsum((k-n*s.p)**2*m for k,m in enumerate(pmf))
            theory=s.p*(1-s.p)*sum(g*(1+(g-1)*s.rho) for g in row["sizes"])
            for i,(x,y) in enumerate([(sum(pmf),1),(mean,n*s.p),(variance,theory)]):
                errors[i]=max(errors[i],abs(x-y))
                near(x,y)
            near(row["prob_empty"]+row["prob_exact"]+row["prob_over"],1)
            near(row["expected_empty"]-row["expected_over"],s.capacity-mean)
            assert r["regret"]>=0
            if s.group==1 or s.rho==0:
                near(row["loss"],row["independent_loss"])
                assert r["best"]==r["independent_best"]
            if reference:
                oracle=distribution(row["sizes"],s.p,s.rho)
                errors[3]=max(errors[3],max(abs(x-y) for x,y in zip(pmf,oracle,strict=True)))
                near(loss(oracle,s.capacity,s.empty,s.excess),row["loss"])
        if s.group==5 and s.excess==5 and s.p==.84 and s.rho in (.25,.85):
            assert r["best"]==([43] if s.rho==.25 else [41]) and r["independent_best"]==[45]
    assert (count,rows)==(120,3240) and errors[3] < 2e-12
    print("120 scenarios / 3240 candidates; maximum mass, mean, variance errors:", *("%.3g"%v for v in errors[:3]))
    if reference:
        print("SciPy/NumPy maximum absolute PMF difference:",format(errors[3],".3g"))


def check_families():
    base=Scenario()
    beta=solve(base)
    shared=solve(replace(base,family="shared"))
    assert beta["best"]==[43] and shared["best"]==[44]
    X={(r["true_family"],r["chosen_family"]):r for r in cross_scores(base,beta)}
    near(X["shared","beta"]["regret"],.0388262082846)
    near(X["beta","shared"]["regret"],.00570125748245)
    for rb,rs in zip(beta["rows"],shared["rows"],strict=True):
        for degree in (1,2):
            near(sum(k**degree*m for k,m in enumerate(rb["pmf"])),
                 sum(k**degree*m for k,m in enumerate(rs["pmf"])))
    # Independently sum over per-group selector subsets; shared groups have two outcomes.
    sizes=(3,2,4)
    p,rho=F(2,3),F(1,4)
    expected=[F(0)]*(sum(sizes)+1)
    for choices in product((0,1),repeat=len(sizes)):
        weight=math.prod(rho if c else 1-rho for c in choices)
        branches=[]
        for g,c in zip(sizes,choices):
            branches.append([(0,1-p),(g,p)] if c else [(k,comb(g,k)*p**k*(1-p)**(g-k)) for k in range(g+1)])
        for branch in product(*branches):
            expected[sum(k for k,_ in branch)]+=weight*math.prod(v for _,v in branch)
    rs=solve(Scenario(capacity=4,low=9,high=9,p=float(p),rho=float(rho),groups=sizes,family="shared"))["rows"][0]
    for a,b in zip(rs["pmf"],expected,strict=True):
        near(a,b)
    for group,rho in [(1,.34),(2,.72),(6,0),(6,1)]:
        s=replace(base,p=.6,rho=rho,group=group,capacity=4,low=0,high=10)
        a,b=solve(s),solve(replace(s,family="shared"))
        assert a["best"]==b["best"]
        for aa,bb in zip(a["rows"],b["rows"],strict=True):
            for x,y in zip(aa["pmf"],bb["pmf"],strict=True):
                near(x,y)
    s=Scenario(capacity=4,low=0,high=10,p=.6,rho=1,empty=1,excess=3,groups=(6,1,1,1,1))
    first,last=solve(s),solve(replace(s,groups=s.groups[::-1]))
    assert first["best"]==[4] and last["best"]==[5]
    near(first["best_loss"],1.6)
    near(last["best_loss"],1.31104)
    near(first["rows"][-1]["loss"],8.56)
    for a,b in zip(first["rows"][-1]["pmf"],last["rows"][-1]["pmf"],strict=True):
        near(a,b)


def compare_csv(path,expected):
    with path.open() as f, expected.open() as g:
        left,right=csv.reader(f),csv.reader(g)
        assert next(left)==next(right)
        for row,ref in zip(left,right,strict=True):
            for x,y in zip(row,ref,strict=True):
                if x!=y:
                    near(x,y,1e-13)


def cli(*args,ok=True):
    proc=subprocess.run([sys.executable,"-B",str(ROOT/"booking.py"),*map(str,args)],capture_output=True,text=True)
    assert proc.returncode==(0 if ok else 2),(proc.stdout,proc.stderr)
    return proc


def check_flow():
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)
        run(dest)
        run_comparison(dest)
        for name in ["policies.csv","candidates.csv","family-cross.csv","group-order.csv"]:
            compare_csv(dest/name,ROOT/"data"/name)
        output=cli("scan","--family","shared","--compare").stdout
        assert "团体最优上限 44" in output and "shared,beta,43,44" in output
        for rho,name in [(.25,"primary-pmf.csv"),(.85,"high-rho-pmf.csv")]:
            out=cli("scan","--rho",rho,"--inspect",43,"--pmf-csv",dest/name,"--csv",dest/"scan.csv")
            assert "arrivals,probability,weighted_loss" in out.stdout
            compare_csv(dest/name,ROOT/"data"/name)
            assert len((dest/"scan.csv").read_text().splitlines())==28
        assert "2|4" in cli("scan","--capacity",4,"--low",0,"--high",7,"--groups","2,5","--inspect",6).stdout
        tiny=cli("scan","--capacity",1,"--low",1,"--high",2,"--p","1e-162","--rho",0,
                 "--group",1,"--empty",0,"--excess","1e12","--inspect",2,"--csv",dest/"tiny.csv")
        with (dest/"tiny.csv").open() as source:
            items=list(csv.DictReader(source))
        assert "团体最优上限 1  最低期望损失" in tiny.stdout
        assert Decimal(items[1]["loss"])==Decimal("1e-312")
        n,prob,weighted=tiny.stdout.splitlines()[-1].split(",")
        assert n=="2" and Decimal(prob)==Decimal("1e-324") and Decimal(weighted)==Decimal("1e-312")
        for args in [("--p","nan"),("--groups","5,x"),("--groups","4,5"),("--inspect",2),("--csv",dest,"--pmf-csv",dest)]:
            assert cli("scan",*args,ok=False).stderr
    proc=subprocess.Popen([sys.executable,"-B",str(ROOT/"booking.py"),"serve","--port","0"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    try:
        url=proc.stdout.readline().strip()
        with urlopen(url,timeout=10) as page:
            assert "逐案比较" in page.read().decode()
        for payload,expected in [({"rho":.85},200),({"groups":[0]},400)]:
            req=Request(url+"model",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
            try:
                with urlopen(req,timeout=10) as resp:
                    assert resp.status==expected and json.load(resp)["best"]==[41]
            except HTTPError as e:
                assert e.code==expected and json.load(e)["error"]
    finally:
        proc.terminate()
        proc.wait(timeout=10)
    print("PASS: exact rational reference, ties, limits, custom groups, CSV regeneration, CLI, local HTTP")


def precision_regression():
    result = solve(Scenario(capacity=1, low=0, high=1, p=1e-100, group=1, rho=0, empty=1, excess=1))
    assert result["best"] == [0, 1]  # tied under the public relative tolerance
    assert result["rows"][0]["policy_regret"] == 1e-100
    assert result["regret"] == 1e-100


    # With rho=1/2, P(both)=(p+p²)/2. Costs 1 each cancel the linear
    # term in loss(2)-loss(1), leaving p² on top of a unit-scale loss.
    pair = Scenario(capacity=1, low=1, high=2, p=1e-100, group=2,
                    rho=.5, empty=1, excess=1, family="shared")
    for family, rate in product(("beta","shared"), (1e-45,1e-100,1e-162)):
        solved = solve(replace(pair,family=family,p=rate))
        assert solved["best"] == [1,2]
        assert solved["rows"][0]["policy_regret"] == 0
        assert Decimal(str(solved["rows"][1]["policy_regret"])) == Decimal(str(rate))**2
    tied = solve(replace(pair,rho=1,excess=0))
    assert tied["best"] == [1,2] and all(r["policy_regret"]==0 for r in tied["rows"])
    output = cli("scan","--capacity",1,"--low",1,"--high",2,"--p","1e-100",
                 "--rho",.5,"--group",2,"--empty",1,"--excess",1,"--family","shared","--inspect",2)
    assert "该订位相对最低损失的后悔 1e-200" in output.stdout

    # Direct checks of the fallback against independent rational enumeration,
    # including both truncated tail orientations and an incomplete second group.
    for family, capacity, rho in product(("beta","shared"),(2,5),(0,.4,1)):
        s = Scenario(capacity=capacity,low=1,high=7,groups=(3,4),
                     p=.25,rho=rho,empty=2,excess=3,family=family)
        rows = solve(s)["rows"]
        losses = []
        for row in rows:
            masses = exact(row["sizes"], F(1,4), F(str(rho)), family)
            losses.append(sum(m*(2*max(capacity-k,0)+3*max(k-capacity,0))
                              for k,m in enumerate(masses)))
        _exact_near_regrets(s,rows)
        for row,loss in zip(rows,losses):
            expected=loss-min(losses)
            assert row["policy_regret"] == Decimal(expected.numerator)/Decimal(expected.denominator)


if __name__=="__main__":
    precision_regression()
    parser=argparse.ArgumentParser()
    parser.add_argument("--reference",action="store_true")
    args=parser.parse_args()
    check_edges()
    check_families()
    check_grid(args.reference)
    check_flow()
