"""Independent review C. Enumerate lattice points and simulate from the stated eligibility rule."""
import csv
import json
import subprocess
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path


def enumerate_pool(cap, job_a, job_b):
    jobs=(job_a,job_b)
    units=[max(F(d,c) for d,c in zip(j,cap)) for j in jobs]
    def fits(x,y):
        return all(x*a+y*b<=c for a,b,c in zip(job_a,job_b,cap))
    def score(x,y):
        return tuple(sorted((units[0]*x,units[1]*y)))
    bound=[min(c//d for c,d in zip(cap,j) if d) for j in jobs]
    points=[p for p in product(range(bound[0]+1),range(bound[1]+1)) if fits(*p)]
    optimum=max(score(*p) for p in points)
    fair=[p for p in points if score(*p)==optimum]
    def schedule(first):
        x=y=0
        while fits(x+1,y) or fits(x,y+1):
            a,b=fits(x+1,y),fits(x,y+1)
            if a and (not b or x*units[0]<y*units[1] or (x*units[0]==y*units[1] and first=="A")):
                x+=1
            else:
                y+=1
        return x,y
    return len(points),fair,max(map(sum,points)),schedule("A"),schedule("B"),score


def main():
    with Path("evidence/v1/grid.csv").open() as f:
        rows=list(csv.DictReader(f))
    for r in rows:
        a=(int(r["a_cpu"]),int(r["a_memory"]))
        b=(int(r["b_cpu"]),int(r["b_memory"]))
        num, fair, volume, ab, ba, score=enumerate_pool((8,8),a,b)
        assert [int(r[k]) for k in ("feasible","ab_a","ab_b","ba_a","ba_b","fair_a","fair_b","fair_ties","max_jobs")]==[
            num,*ab,*ba,*fair[0],len(fair),volume]
    print("All grid allocations replayed",len(rows))
    cap,a,b=(6,12),(1,1),(1,3)
    _,fair,_,ab,_,score=enumerate_pool(cap,a,b)
    print("Rectangular pool",ab,score(*ab),fair,score(*fair[0]))
    cmd=[sys.executable,"ledger.py","--capacity","6,12","--a","1,1","--b","1,3","--json"]
    result=json.loads(subprocess.check_output(cmd))["policies"]
    assert result["dominant"]["counts"]==list(ab) and result["fair"]["counts"]==list(fair[0])
    for k in (6,7):
        args=[sys.executable,"ledger.py","--case","coarse","--split",str(k),"--json"]
        row=json.loads(subprocess.check_output(args))["policies"]["fair"]
        print("Discrete optimum",k,row["counts"],row["sorted"][0])


if __name__=="__main__":
    main()
