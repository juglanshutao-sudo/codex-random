"""Measured cost to damp the transverse (1,n) stripe to one percent."""
from pathlib import Path
import argparse
import numpy as np
from axis import Grid, Relax, METHODS, mode, norm
from study import write_csv


def scan(n, out):
    rows=[]
    for stretch in np.linspace(1,8,113):  # 1/16 steps, inclusive
        g=Grid(n,float(stretch))
        row=dict(n=n,stretch=stretch,p=1,q=n,target=.01)
        for method in METHODS:
            s=Relax(g,method)
            u=mode(n,1,n)
            initial=norm(u)
            setup,cost=s.work()
            k=0
            while norm(u)>.01*initial:
                u=s.step(u)
                k+=1
            row[method+"_sweeps"]=k
            row[method+"_work"]=setup+k*cost
        row["x_beats_point"]=int(row["line-x_work"]<row["point_work"])
        rows.append(row)
    out.mkdir(exist_ok=True,parents=True)
    write_csv(out,"payback.csv",rows)
    first=next((r for r in rows if r["x_beats_point"]),None)
    print("first sampled stretch with lower X-line work:",first["stretch"] if first else "none")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,default=Path("evidence"))
    ap.add_argument("--n",type=int,default=31)
    scan(**vars(ap.parse_args()))
