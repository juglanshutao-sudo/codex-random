"""Audit exact support, numerical equality and noisy discrimination for two impulses."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from quietbridge import LENGTH, WINDOWS, Transform, distance_model
from study import csvout, plt, savefig


def inspect(tr, separation, offset, sigma):
    if not 1 <= separation <= 256 or not 0 <= offset < tr.hop:
        raise ValueError("separation must be in [1,256] and offset in [0,hop)")
    left = 384+offset
    right = left+separation
    x = np.zeros(LENGTH)
    x[left], x[right] = 1.25, .68
    y = x.copy()
    y[right] *= -1
    a, b = abs(tr.analysis(x)), abs(tr.analysis(y))
    d, tie, p = distance_model(a,b,sigma)
    centers = np.arange(0,LENGTH+1,tr.hop)
    # Independent support test in unpadded sample coordinates. A sample at a
    # zero endpoint contributes nothing even when the nominal frame contains it.
    contributors = []
    for center in centers:
        rel_left = left-center+tr.size//2
        rel_right = right-center+tr.size//2
        if (0 <= rel_left < tr.size and 0 <= rel_right < tr.size and
                tr.window[rel_left] != 0 and tr.window[rel_right] != 0):
            contributors.append(int(center))
    return dict(window=tr.kind,size=tr.size,hop=tr.hop,separation=separation,
                offset=offset,left=left,right=right,sigma=sigma,shared_frames=len(contributors),
                shared_centers=" ".join(map(str,contributors)),
                changed_frames=int(np.sum(np.any(a!=b,axis=1))),exact_equal=int(np.array_equal(a,b)),
                numerical_tie=int(tie),distance=d,predicted_error=p)


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    rows = [inspect(tr,d,offset,.03) for window in WINDOWS for hop in (16,32)
            for tr in [Transform(128,hop,window)] for d in range(88,133) for offset in range(hop)]
    csvout(out/"alignments.csv",rows)
    summary=[]
    for kind in WINDOWS:
        for hop in (16,32):
            for separation in range(88,133):
                group = [r for r in rows if (r["window"],r["hop"],r["separation"])==(kind,hop,separation)]
                summary.append(dict(window=kind,hop=hop,separation=separation,alignments=hop,
                                    shared=sum(r["shared_frames"]>0 for r in group),
                                    exact_equal=sum(r["exact_equal"] for r in group),
                                    weak_distinct=sum(r["exact_equal"]==0 and r["predicted_error"]>=.45 for r in group),
                                    min_d=min(r["distance"] for r in group),max_d=max(r["distance"] for r in group)))
    csvout(out/"summary.csv",summary)
    fig,axes = plt.subplots(1,2,figsize=(9,3.8),layout="constrained",sharey=True)
    colors=["#dde1e4","#e7a855","#08665e"]
    for ax,kind in zip(axes,WINDOWS):
        grid = np.zeros((32,45),dtype=int)
        for r in rows:
            if r["window"]==kind and r["hop"]==32:
                grid[r["offset"],r["separation"]-88] = (0 if r["exact_equal"] else
                                                          1 if r["predicted_error"]>=.45 else 2)
        ax.imshow(grid,origin="lower",extent=[87.5,132.5,-.5,31.5],interpolation="nearest",
                  aspect="auto",cmap=ListedColormap(colors),vmin=0,vmax=2)
        ax.set(xlabel="Pulse separation (samples)",title=kind.capitalize()+" window")
    axes[0].set_ylabel("Pulse offset within a 32-sample hop")
    fig.suptitle("A one-sample shift can change which pulses share a frame")
    fig.legend(handles=[Patch(color=color,label=label) for color,label in
                        zip(colors,["Identical magnitudes","Distinct, error ≥ 45%","Distinct, error < 45%"])],
               loc="outside lower center",ncol=3,fontsize=9)
    savefig(fig,out/"alignment.png")
    print(json.dumps(dict(cases=len(rows),exact_equal=sum(r["exact_equal"] for r in rows),
                          support_mismatches=sum((r["shared_frames"]==0)!=bool(r["exact_equal"])
                                                 for r in rows)),indent=2))


def bootstrap(controls,out):
    """Descriptive seed-block percentile intervals for a fixed set of three families."""
    with (controls/"fixed-reconstruction.csv").open() as f:
        blind=list(csv.DictReader(f))
    with (controls/"templates.csv").open() as f:
        oracle=list(csv.DictReader(f))
    by_group={}
    for r in oracle:
        if r["mode"]=="fixed_bridge":
            key = float(r["bridge"]), "known templates"
            by_group.setdefault(key,{}).setdefault(int(r["seed"]),[]).append(float(r["predicted"]))
    for r in blind:
        if int(r["iteration"])==128:
            key = float(r["bridge"]), r["method"]
            by_group.setdefault(key,{}).setdefault(int(r["seed"]),[]).append(1-float(r["correct"]))
    groups=[]
    sampled = np.random.default_rng(20304).integers(0,8,(10000,8))
    for (level,method),blocks in sorted(by_group.items()):
        if set(blocks)!=set(range(8)) or any(len(b)!=3 for b in blocks.values()):
            raise ValueError("expected three families for each of eight seed blocks")
        means = np.array([np.mean(blocks[i]) for i in range(8)])
        low,high = np.quantile(means[sampled].mean(axis=1),[.025,.975])
        groups.append(dict(bridge=level,method=method,error=float(means.mean()),low=float(low),
                           high=float(high),seed_blocks=8,bootstrap_draws=10000))
    out.mkdir(parents=True,exist_ok=True)
    csvout(out/"fixed-intervals.csv",groups)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    scan=sub.add_parser("scan",help="sweep all alignments at two hop sizes")
    scan.add_argument("--out",type=Path,required=True)
    sample=sub.add_parser("probe",help="display exact frame centers for one pulse pair")
    sample.add_argument("--separation",type=int,required=True)
    sample.add_argument("--offset",type=int,default=0)
    sample.add_argument("--window",choices=WINDOWS,default="hann")
    sample.add_argument("--hop",type=int,choices=(16,32),default=32)
    sample.add_argument("--sigma",type=float,default=.03)
    ci=sub.add_parser("intervals",help="seed-block intervals on fixed-bridge outputs")
    ci.add_argument("--controls",type=Path,required=True)
    ci.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    try:
        if args.command=="scan":
            run(args.out)
        elif args.command=="intervals":
            bootstrap(args.controls,args.out)
        else:
            print(json.dumps(inspect(Transform(128,args.hop,args.window),args.separation,args.offset,args.sigma),
                             indent=2))
    except (ValueError,OSError) as e:
        parser.exit(2,f"error: {e}\n")
