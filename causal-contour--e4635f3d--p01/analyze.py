"""Score all rows without converting large estimates to binary64."""
import argparse
import csv
import math
import statistics
from decimal import Decimal
from itertools import product
from pathlib import Path

import mpmath as m

from study import METHODS, OFFSETS, REGISTERED_BUDGETS, TRAIN_DELAYS


def q90(xs):
    ordered = sorted(xs)
    return ordered[math.ceil(.9*len(ordered))-1]


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def err(row):
    return m.mpf(row["scaled_abs_error"]) if row["status"] == "numeric" else m.inf


def ratio(p, q):
    if p == q == 0:
        return m.mpf(1)
    return p/q if q else m.inf


def complete(rows, families, delays):
    expected=set(product(families, delays, OFFSETS, METHODS, ("raw","shift")))
    observed={(r["family"],Decimal(r["delay"]),r["offset"],r["method"],r["path"]) for r in rows}
    return len(rows)==len(expected) and observed==expected


def scores(rows):
    result = []
    for budget in sorted({int(r["budget"]) for r in rows}):
        numeric = [r for r in rows if int(r["budget"]) == budget and r["zone"]=="post"]
        training = [r for r in numeric if r["split"]=="development"]
        dev = [r for r in training if r["path"]=="raw"]
        if (budget in REGISTERED_BUDGETS and complete(training, ("decay","ring"), TRAIN_DELAYS)
                and all(r["status"]=="numeric" for r in dev)):
            fastest = min(METHODS,key=lambda alg: statistics.median(
                float(r["seconds"]) for r in dev if r["method"]==alg))
        else:
            fastest = ""
        for split in ("development","family_holdout","delay_holdout","joint_holdout","control","exploratory"):
            part = [r for r in numeric if r["split"] == split]
            if not part:
                continue
            target_families = ("diffusion",) if split=="joint_holdout" else ("decay","ring")
            registered = bool(fastest and split in ("joint_holdout","delay_holdout")
                              and complete(part, target_families, (Decimal("4"),)))
            for alg in METHODS:
                raw = [r for r in part if r["method"]==alg and r["path"]=="raw"]
                shifted = [r for r in part if r["method"]==alg and r["path"]=="shift"]
                k = lambda r:(r["family"],r["delay"],r["offset"])
                pairs = zip(sorted(raw,key=k), sorted(shifted,key=k))
                wins = sum(err(r)<err(s) for r,s in pairs)
                er, es = q90([err(r) for r in raw]),q90([err(r) for r in shifted])
                result.append(dict(budget=budget,split=split,method=alg,n=len(raw),
                    raw_p90=m.nstr(er,10),shift_p90=m.nstr(es,10),ratio=m.nstr(ratio(er,es),10),
                    raw_wins=wins,fastest_development_method=fastest,registered_test=registered))
    return result


def plot(rows, summary, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import Normalize

    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,
                         "axes.spines.right":False,"figure.facecolor":"#faf9f5"})
    fig=plt.figure(figsize=(12.5,8.6),layout="constrained")
    grid=fig.add_gridspec(3,1,height_ratios=[.48,2.0,1.65])
    head=fig.add_subplot(grid[0]);head.axis("off")
    head.text(0,1,"Before the wave arrives",va="top",weight="bold",fontsize=24)
    head.text(0,.16,"Inverse Laplace reconstruction  /  peak-normalized absolute error",fontsize=12,color="#374d58")
    ax=fig.add_subplot(grid[1])
    selected_family="decay" if any(r["family"]=="decay" for r in rows) else rows[0]["family"]
    delay=max((r["delay"] for r in rows),key=Decimal)
    budget=min(int(r["budget"]) for r in rows)
    pocket=[r for r in rows if r["family"]==selected_family and r["delay"]==delay and
            int(r["budget"])==budget]
    offsets=sorted({r["offset"] for r in pocket},key=float)
    stripes=[(alg,path) for path in ("raw","shift") for alg in METHODS]
    lookup={(r["method"],r["path"],r["offset"]):r for r in pocket}
    colors=np.empty((6,len(offsets)));labels=[]
    for i,(alg,path) in enumerate(stripes):
        line=[]
        for j,u in enumerate(offsets):
            r=lookup[alg,path,u]
            z=float(r["log10_error"])
            colors[i,j]=np.clip(z,-16,1) if not math.isnan(z) else 1
            if r["status"].startswith("analytic"):
                label="A"
            elif not math.isfinite(z):
                label="0" if z==-math.inf else "!"
            elif z>1:
                label=f"+{math.floor(z)}" if z<10000 else f"{z:.0e}"
            else:
                label=""
            line.append(label)
        labels.append(line)
    im=ax.imshow(colors,aspect="auto",cmap="magma",norm=Normalize(-16,1))
    for i,line in enumerate(labels):
        for j,label in enumerate(line):
            if label:
                ax.text(j,i,label,ha="center",va="center",fontsize=8,
                        color="white" if colors[i,j]<-5 else "#1d1b15")
    ax.set_yticks(range(6),[f"{p}  ·  {a}" for a,p in stripes])
    ax.set_xticks(range(len(offsets)),[f"{float(v):.3g}" for v in offsets],rotation=32,ha="right")
    ax.set_xlabel("Offset from known delay (time units)   ·   A = analytic boundary/support")
    ax.set_title(f"01   Signed offsets around the {selected_family} front     /     delay {delay}, budget {budget}",loc="left",weight="bold")
    if "0" in offsets:
        j=offsets.index("0")
        for x in (j-.5,j+.5):
            ax.axvline(x,color="cyan",linewidth=.8)
    ax.axhline(2.5,color="white",linewidth=1.5)
    color=fig.colorbar(im,ax=ax,shrink=.8,pad=.015,ticks=[-16,-12,-8,-4,0,1])
    color.set_label("log₁₀ error, clipped")
    ax2=fig.add_subplot(grid[2])
    splits=[s for s in ["joint_holdout","delay_holdout","family_holdout","development","control","exploratory"]
            if any(r["split"]==s for r in summary)]
    block=[r for r in summary if r["split"]==splits[0]]
    budgets=sorted({r["budget"] for r in block})
    palette=["#9c4333","#00755c","#51488c"]
    for n,alg in enumerate(METHODS):
        series=sorted([r for r in block if r["method"]==alg],key=lambda r:r["budget"])
        for metric,style,mark in [("raw_p90","--","o"),("shift_p90","-","s")]:
            vals=[float(m.log10(max(m.mpf("1e-300"),m.mpf(r[metric])))) for r in series]
            ax2.plot(budgets,vals,style,marker=mark,color=palette[n],label=alg+" · "+metric.split("_")[0])
    ax2.set_xticks(budgets)
    ax2.set_xlabel("Maximum transform calls per query")
    ax2.set_ylabel("log₁₀ P90 error")
    ax2.grid(axis="y",alpha=.22)
    ax2.legend(ncol=3,fontsize=8,loc="best")
    ax2.set_title("02   Post-front error across budgets     /     "+splits[0].replace("_"," "),loc="left",weight="bold")
    fig.savefig(out/"fronts.png",dpi=140)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    rows=read(args.folder/"samples.csv")
    results=scores(rows)
    with (args.folder/"scores.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,results[0].keys(),lineterminator="\n");w.writeheader();w.writerows(results)
    with (args.folder/"holdout.csv").open("w",newline="") as f:
        fields = ("budget","split","speed_baseline","baseline_p90","shift_method","shift_p90",
                  "improvement","tenfold","most_accurate_raw","best_raw_p90")
        w=csv.writer(f,lineterminator="\n")
        w.writerow(fields)
        for r in results:
            if not r["registered_test"] or r["method"]!=r["fastest_development_method"]:
                continue
            peers=[k for k in results if k["budget"]==r["budget"] and k["split"]==r["split"]]
            best=min(peers,key=lambda k:m.mpf(k["raw_p90"]))
            w.writerow((r["budget"],r["split"],r["method"],r["raw_p90"],r["method"],
                        r["shift_p90"],r["ratio"],m.mpf(r["ratio"])>=10,best["method"],best["raw_p90"]))
    plot(rows,results,args.folder)
    print("Wrote scores.csv, holdout.csv and fronts.png")


if __name__=="__main__":
    main()
