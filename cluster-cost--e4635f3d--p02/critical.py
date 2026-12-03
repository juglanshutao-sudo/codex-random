"""Compare short and extended L=24 critical production runs, using CSV evidence."""
import argparse
import csv
import os
import tempfile
from pathlib import Path

import numpy as np

from experiment import TC


def target(path, table):
    with (path/(table+".csv")).open() as stream:
        return [r for r in csv.DictReader(stream)
                if int(r["L"])==24 and abs(float(r["T"])-TC)<1e-8
                and r["obs"]=="abs_m" and r["length"]=="full"]


def draw(short, long, dest):
    with tempfile.TemporaryDirectory() as cache:
        os.environ.setdefault("MPLCONFIGDIR",cache)
        os.environ.setdefault("XDG_CACHE_HOME",cache)
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig,(left,right)=plt.subplots(1,2,figsize=(10.8,4.2),layout="constrained")
        for data,color in [(short,"#9c6251"),(long,"#195d73")]:
            r=target(data,"ratios")
            if not r:
                raise ValueError(f"missing critical L=24 rows in {data}")
            primary=next(s for s in r if s["primary"]=="True")
            width=int(primary["batch_width"])
            blocks=width*int(primary["batches_per_chain"])
            with (data/"cost.csv").open() as file:
                chains=next(int(s["chains"]) for s in csv.DictReader(file)
                            if s["method"]=="metro" and int(s["L"])==24 and abs(float(s["T"])-TC)<1e-8)
            label=f"{blocks:,} blocks · {chains} chains"
            x=np.array([int(s["batch_width"]) for s in r])
            y=np.array([float(s["ratio"]) for s in r])
            lower=np.array([float(s["lower_95"]) for s in r])
            upper=np.array([float(s["upper_95"]) for s in r])
            left.plot(x,y,"o-",label=label,color=color)
            left.fill_between(x,lower,upper,color=color,alpha=.14)
        left.set(title="Sensitivity of the efficiency ratio",ylabel="Wolff / Metropolis ESS per neighbor check")
        data=target(long,"scales")
        for m,color in (("metro","#9c6251"),("wolff","#195d73")):
            r=[s for s in data if s["method"]==m]
            right.plot([int(s["batch_width"]) for s in r],[float(s["ess_per_million"]) for s in r],
                       marker="o",color=color,label=m)
        right.set(title="Long-chain production budget",yscale="log",ylabel="ESS per million neighbor checks")
        for ax in (left,right):
            ax.axvline(width,color=".45",lw=1,ls="--")
            ax.set_xscale("log",base=2)
            ax.set_xlabel("Blocks per variance batch")
            ax.grid(axis="y",alpha=.2)
            ax.spines[["top","right"]].set_visible(False)
            ax.legend(fontsize=9)
        fig.suptitle("Absolute magnetization at the critical point  |  24 × 24",fontweight="bold",fontsize=14)
        dest.parent.mkdir(parents=True,exist_ok=True)
        fig.savefig(dest,dpi=150)
        plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("short",type=Path);p.add_argument("long",type=Path);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    draw(a.short,a.long,a.out)
