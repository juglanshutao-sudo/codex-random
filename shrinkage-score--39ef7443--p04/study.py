"""Run, summarize, inspect and visualize a paired simulation."""
import argparse
import csv
import itertools
import json
import math
import os
import platform
import tempfile
import time
from pathlib import Path

# The workload consists of small matrices. One BLAS thread per process.
for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[var] = "1"
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir())/"shrinkage-39ef7443-mpl"))
os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("XDG_CACHE_HOME", str(Path(tempfile.gettempdir())/"shrinkage-39ef7443-cache"))

import matplotlib
import numpy as np
import scipy
from scipy.stats import t
from shrinkage import (GRID, LAWS, METHODS, SPECTRA, data_seed, draw, evaluate,
                       population)

RATIOS = (.25, .75, 1., 2.)
BASE = 394404
META = ("law", "spectrum", "p", "n", "requested_ratio")


def grid(profile):
    if profile == "demo":
        return [(law,s,16,round(16/r),r) for law,s,r in (
            ("gaussian","sphere",1.),("gaussian","spike",.75),
            ("gaussian","geometric",2.),("t6","spike",1.))]
    return [(law,s,p,round(p/r),r) for law in LAWS for s in SPECTRA
            if law == "gaussian" or s in ("sphere","spike")
            for p in (16,32,64) for r in RATIOS]


def interval(values):
    if not np.isfinite(values).all() or len(values) < 2:
        return (None, None)
    half = t.ppf(.975,len(values)-1)*np.std(values,ddof=1)/math.sqrt(len(values))
    return (values.mean()-half, values.mean()+half)


def wilson(k, n):
    z = 1.959963984540054
    frac = k/n
    den = 1+z*z/n
    c = (frac+z*z/(2*n))/den
    w = z*math.sqrt(frac*(1-frac)/n+z*z/(4*n*n))/den
    return (max(0.,c-w),min(1.,c+w))


def ordered(a,b):
    equal = np.isclose(a,b,rtol=1.e-10,atol=1.e-12)
    return np.where(equal,0,np.where(a < b,-1,1))


def do_run(out, cells, reps, seed):
    out.mkdir(parents=True,exist_ok=True)
    begun = time.perf_counter()
    a = np.empty((len(cells),reps,5))
    fro,score = np.empty_like(a),np.empty_like(a)
    fg = np.empty((len(cells),reps,len(GRID)))
    sg,cv = np.empty_like(fg),np.empty_like(fg)
    rank = np.empty((len(cells),reps),dtype="U10")
    fold_rank = np.empty((len(cells),reps,4),dtype='U10')
    for i,(law,s,p,n,_) in enumerate(cells):
        cov = population(p,s)
        chol = np.linalg.cholesky(cov)
        for j in range(reps):
            x = draw(data_seed(seed,law,s,p,n,j),n,chol,law)
            (a[i,j],fro[i,j],score[i,j],fg[i,j],sg[i,j],cv[i,j],rank[i,j],
             fold_rank[i,j]) = evaluate(x,cov,return_fold_ranks=True)
    np.savez_compressed(out/"raw.npz",alpha=a,fro=fro,score=score,grid_fro=fg,
                        grid_score=sg,cv=cv,rank=rank,grid=GRID,fold_rank=fold_rank)
    manifest = {"schema":2,"cells":[dict(zip(META,c)) for c in cells],"methods":METHODS,
                "datasets_per_cell":reps,"seed":seed,"folds":4,"elapsed_seconds":round(time.perf_counter()-begun,3),
                "python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,
                "matplotlib":matplotlib.__version__}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
    summarize(out)


def write_rows(path, header, rows):
    with path.open("w",newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def summarize(out):
    manifest=json.loads((out/"manifest.json").read_text())
    cells = manifest["cells"]
    with np.load(out/"raw.npz") as raw:
        fs,ss,fg,sg = (raw[k] for k in ("fro","score","grid_fro","grid_score"))
        alpha, rank = raw["alpha"], raw["rank"]
        nrep = fs.shape[1]
        pairs,overview,methods,boundaries=[],[],[],[]
        cv_zero = raw['cv'][:,:,0]
        fold_ranks = raw['fold_rank'] if 'fold_rank' in raw else None
        for i,cell in enumerate(cells):
            meta=[cell[k] for k in META]
            n, p, folds = cell["n"], cell["p"], manifest["folds"]
            train = n - np.bincount(np.arange(n) % folds, minlength=folds)
            numerical = None if fold_ranks is None else np.count_nonzero(fold_ranks[i] == "numerical")
            boundaries.append([*meta, nrep, "/".join(map(str,train)), np.count_nonzero(train < p),
                               numerical, np.sum(~np.isfinite(cv_zero[i])),
                               np.sum((rank[i] == "ok") & ~np.isfinite(cv_zero[i])),
                               alpha[i,:,4].min(), alpha[i,:,4].max()])
            fa,sa = GRID[fg[i].argmin(1)], GRID[sg[i].argmin(1)]
            exceeds = np.count_nonzero(np.abs(fa-sa) >= .1-1e-12)
            diff = ss[i,:,4]-ss[i,:,3]
            overview.append([*meta,nrep,fa.mean(),sa.mean(),np.count_nonzero(fa==sa),exceeds,
                             *wilson(exceeds,nrep),diff.mean(),*interval(diff)])
            for j,name in enumerate(METHODS):
                v = ss[i,:,j]
                methods.append([*meta,name,nrep,np.mean(alpha[i,:,j]),np.mean(fs[i,:,j]),
                                np.mean(v),np.median(v),np.isinf(v).sum(),
                                np.count_nonzero(rank[i]=="structural") if j==0 else 0,
                                np.count_nonzero(rank[i]=="numerical") if j==0 else 0])
            for j,k in itertools.combinations(range(len(METHODS)),2):
                fsign = ordered(fs[i,:,j],fs[i,:,k])
                ssign = ordered(ss[i,:,j],ss[i,:,k])
                double = np.isinf(ss[i,:,j]) & np.isinf(ss[i,:,k])
                flipped = (fsign*ssign == -1) & ~double
                count = flipped.sum()
                pairs.append([*meta,METHODS[j],METHODS[k],nrep,count,*wilson(count,nrep),
                              np.count_nonzero((fsign*ssign==1)&~double),
                              np.count_nonzero((fsign*ssign==0)&~double),double.sum()])
    write_rows(out/"conditions.csv",[*META,"datasets","oracle_fro_alpha","oracle_score_alpha","same_oracle",
               "gap_at_least_0.10","gap_low","gap_high","CV_minus_OAS_score","delta_low","delta_high"],overview)
    write_rows(out/"method_risks.csv",[*META,"method","datasets","mean_alpha","mean_fro","mean_score","median_score",
               "inf_scores","structural","numerical"],methods)
    write_rows(out/"pair_ranks.csv",[*META,"a","b","datasets","reversed","reversed_low","reversed_high","same_order",
               "tied_either","both_infinite"],pairs)
    write_rows(out/"fold_boundary.csv",[*META,"datasets","train_rows_per_fold","structural_folds_per_dataset",
               "numerical_folds_total","datasets_cv_zero_unavailable","full_ok_cv_zero_unavailable",
               "selected_alpha_min","selected_alpha_max"],boundaries)
    plot(out, cells, overview, fg, sg)


def plot(out,cells,rows,fg,sg):
    import matplotlib.pyplot as plt
    with plt.rc_context({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,
                         "axes.titlelocation":"left","font.size":10}):
        fig,axes=plt.subplots(1,2,figsize=(10.6,4),layout="constrained")
        target=next((i for i,c in enumerate(cells) if c["spectrum"]=="spike" and c["requested_ratio"]==.75),0)
        c=cells[target]
        # Use only alphas where both objectives are finite, to retain readable axes near singularity.
        positive=GRID>=.05
        f=fg[target,:,positive].mean(axis=1)
        s=sg[target,:,positive].mean(axis=1)
        for y,label,color in ((f,"Matrix recovery","#186B79"),(s,"Prediction","#BF542F")):
            scaled=y/y.min()
            axes[0].plot(GRID[positive],scaled,label=label,color=color,lw=2.4)
            k=np.argmin(y)
            axes[0].scatter(GRID[positive][k],scaled[k],color=color,zorder=3)
        axes[0].set(xlabel="Shrinkage intensity",ylabel="Mean loss / minimum shown",ylim=(.94,None),
                    title=f"A   Two risks on one path\n{c['spectrum']}, p={c['p']}, n={c['n']}")
        axes[0].legend(frameon=False)
        focus_p,focus_law=cells[0]["p"],cells[0]["law"]
        choices=[(i,c) for i,c in enumerate(cells) if c["p"]==focus_p and c["law"]==focus_law]
        for spec,color in (("sphere","#8A8377"),("spike","#186B79"),("geometric","#BF542F"),("weak","#416DAB"),("block","#7D4C80")):
            subset=[(c["requested_ratio"],rows[i][10],rows[i][11],rows[i][9]/rows[i][5])
                    for i,c in choices if c["spectrum"]==spec]
            if subset and (len(cells)==1 or spec in ("sphere","spike","geometric")):
                r,lo,hi,frac=np.array(subset).T
                axes[1].errorbar(r,frac,yerr=[np.maximum(0,frac-lo),np.maximum(0,hi-frac)],marker="o",
                                 color=color,label=spec,capsize=3)
        axes[1].set(title=f"B   How often do the optima differ?\n{focus_law.capitalize()} samples, p={focus_p}",
                    xlabel="Requested dimension / sample size",ylabel="P(oracle intensity gap ≥ 0.10)",ylim=(-.05,1.05),
                    xticks=sorted({c["requested_ratio"] for _,c in choices}))
        axes[1].legend(frameon=False)
        for ax in axes:
            ax.grid(axis="y",alpha=.16)
        fig.savefig(out/"comparison.png",dpi=155)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    run=commands.add_parser("run",help="simulate predefined cells")
    run.add_argument("--profile",choices=("demo","full"),default="demo")
    run.add_argument("--datasets",type=int,default=100)
    run.add_argument("--seed",type=int,default=BASE)
    run.add_argument("--out",type=Path,required=True)
    cell=commands.add_parser("cell",help="simulate one user-selected cell")
    cell.add_argument("--law",choices=LAWS,default="gaussian")
    cell.add_argument("--spectrum",choices=SPECTRA,default="spike")
    cell.add_argument("--p",type=int,default=16)
    cell.add_argument("--n",type=int,default=21)
    cell.add_argument("--datasets",type=int,default=100)
    cell.add_argument("--seed",type=int,default=BASE)
    cell.add_argument("--out",type=Path,required=True)
    again=commands.add_parser("summarize",help="regenerate tables and plate from raw data")
    again.add_argument("out",type=Path)
    args=parser.parse_args()
    if args.command=="summarize":
        summarize(args.out)
        return
    if args.datasets < 2 or args.seed < 0:
        parser.error("at least two datasets and a nonnegative seed required")
    if args.command=="cell":
        if args.p<2 or args.n<4:
            parser.error("dimension >=2 and n >=4 required for four folds")
        cells=[(args.law,args.spectrum,args.p,args.n,args.p/args.n)]
    else:
        cells=grid(args.profile)
    do_run(args.out,cells,args.datasets,args.seed)
    print(f"{len(cells)} conditions × {args.datasets} paired datasets → {args.out}")

if __name__=="__main__":
    main()
