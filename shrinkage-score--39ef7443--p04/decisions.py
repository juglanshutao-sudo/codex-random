"""Measure the cost of selecting shrinkage under the other loss on paired draws."""
import argparse
import itertools
import json
from pathlib import Path

from study import META, interval, ordered, write_rows
import numpy as np


def oracle_cost(fro, score):
    """Each row is a dataset; columns enumerate the same candidate grid."""
    fi = np.argmin(fro, axis=1)
    si = np.argmin(score, axis=1)
    row = np.arange(len(fro))
    # Full shrinkage supplies a finite score in all supported experiments.
    if not np.all(np.isfinite(score[row, si])):
        raise ValueError("at least one finite population score per dataset is required")
    return fi, si, fro[row, si] - fro[row, fi], score[row, fi] - score[row, si]


def flip_cost(fa, fb, sa, sb):
    """Pay the within-pair margin when the two metrics strictly reverse ranks."""
    resolved = ~(np.isinf(sa) & np.isinf(sb))
    reverse = resolved & (ordered(fa, fb)*ordered(sa, sb) == -1)
    fro = np.zeros(len(fa))
    score = np.zeros(len(fa))
    fro[reverse] = np.abs(fa[reverse] - fb[reverse])
    score[reverse] = np.abs(sa[reverse] - sb[reverse])
    return resolved, reverse, fro, score


def cost_summary(values, *, report_interval=True):
    """Extended-real mean and empirical quantiles. Missing intervals stay blank."""
    if not len(values):
        return [0, 0, None, None, None, None, None]
    if np.isnan(values).any() or np.min(values) < 0:
        raise ValueError("expected nonnegative extended-real costs")
    quantiles = np.quantile(values,[.5,.9],method="inverted_cdf")
    bounds = interval(values) if report_interval else (None,None)
    return [len(values),np.isinf(values).sum(),np.mean(values),*bounds,*quantiles]


STATS = ["datasets","infinite","mean","mean_low","mean_high","median","q90"]


def report_mean_interval(cell, *, matrix_loss, includes_sample):
    """Avoid t intervals when the loss need not have a finite second moment."""
    if matrix_loss:
        # One row of radius R can produce O(R^4) squared covariance loss.
        # Elliptical t6 has a finite fourth moment but no eighth moment.
        return cell["law"] != "t6"
    return not (includes_sample and cell["n"] <= cell["p"]+3)


def describe(archive, out):
    manifest = json.loads((archive/"manifest.json").read_text())
    out.mkdir(parents=True, exist_ok=True)
    grid_rows, pair_rows = [], []
    with np.load(archive/"raw.npz") as raw:
        fs, ss = raw["fro"], raw["score"]
        fg, sg, grid = raw["grid_fro"], raw["grid_score"], raw["grid"]
    ncell, nrep = fs.shape[:2]
    matrix_cost, pred_cost = np.empty((ncell, nrep)), np.empty((ncell, nrep))
    chosen_f, chosen_s = np.empty((ncell,nrep),int),np.empty((ncell,nrep),int)
    for i, cell in enumerate(manifest["cells"]):
        meta = [cell[k] for k in META]
        fi, si, fcost, scost = oracle_cost(fg[i], sg[i])
        matrix_cost[i], pred_cost[i], chosen_f[i], chosen_s[i] = fcost, scost, fi, si
        for name, values in (("matrix_at_score_optimum",fcost),("score_at_matrix_optimum",scost)):
            allow = report_mean_interval(cell,matrix_loss=(name == "matrix_at_score_optimum"),includes_sample=True)
            grid_rows.append([*meta,name,*cost_summary(values,report_interval=allow)])
        for a, b in itertools.combinations(range(len(manifest["methods"])), 2):
            names = [manifest["methods"][j] for j in (a,b)]
            valid, flip, f, s = flip_cost(fs[i,:,a],fs[i,:,b],ss[i,:,a],ss[i,:,b])
            for name, values in (("matrix_at_score_winner",f),("score_at_matrix_winner",s)):
                allow = report_mean_interval(cell,matrix_loss=(name == "matrix_at_score_winner"),
                                             includes_sample=("sample" in names))
                for subset, take in (("all_resolved",valid),("flips_only",flip)):
                    pair_rows.append([*meta,*names,name,subset,nrep,np.count_nonzero(~valid),
                                      np.count_nonzero(flip),*cost_summary(values[take],report_interval=allow)])
    write_rows(out/"grid_cost.csv",[*META,"cost",*STATS],grid_rows)
    write_rows(out/"pair_cost.csv",[*META,"a","b","cost","subset","source_datasets","both_infinite",
               "strict_flips",*STATS],pair_rows)
    np.savez_compressed(out/"grid_cost.npz",matrix_cost=matrix_cost,score_cost=pred_cost,
                        matrix_choice=chosen_f,score_choice=chosen_s,grid=grid)
    focus=next((i for i,c in enumerate(manifest["cells"])
                if (c["law"],c["spectrum"],c["p"],c["n"])==("gaussian","spike",16,21)),0)
    plot(out,manifest["cells"][focus],fs[focus],ss[focus],pred_cost[focus],manifest["methods"])


def plot(out,cell,fs,ss,grid_cost,methods):
    import matplotlib.pyplot as plt
    a,b = methods.index("OAS"), methods.index("CV")
    fx, sy = fs[:,b]-fs[:,a], ss[:,b]-ss[:,a]
    valid, flip, _, pair_cost = flip_cost(fs[:,a],fs[:,b],ss[:,a],ss[:,b])
    fig,(left,right)=plt.subplots(1,2,figsize=(10.4,4.1),layout="constrained")
    for take,col,label in ((~flip,"#8A9195","same order or tied"),(flip,"#C35836","rank reversal")):
        finite=take & np.isfinite(fx) & np.isfinite(sy)
        left.scatter(fx[finite],sy[finite],c=col,s=19,alpha=.8,label=f"{label} ({finite.sum()})")
    left.axhline(0,c="#555",lw=.8)
    left.axvline(0,c="#555",lw=.8)
    left.set(xlabel="Difference in normalized squared matrix loss",ylabel="Difference in prediction loss (nat/dim)",
             title="A   Paired losses, CV minus OAS")
    left.legend(frameon=False,fontsize=8)
    finite_costs = np.r_[grid_cost[np.isfinite(grid_cost)],pair_cost[valid & np.isfinite(pair_cost)]]
    end = max(.01,float(finite_costs.max(initial=0.)))
    for values,color,label in ((grid_cost,"#16717A","21-point oracle grid"),
                               (pair_cost[valid],"#C35836","OAS vs CV")):
        finite=np.sort(values[np.isfinite(values)])
        if finite.size:
            # Prepend zero so the step at the smallest positive cost is visible.
            right.step(np.r_[0.,finite,end],np.r_[0.,np.arange(1,len(finite)+1)/len(values),len(finite)/len(values)],where="post",
                       label=f"{label} ({np.isinf(values).sum()} infinite)",c=color,lw=2)
    right.set_xscale("symlog",linthresh=.01)
    ticks=[0.,.01,.1,1.,10.,100.,1000.]
    right.set_xticks([v for v in ticks if v <= end],labels=[f"{v:g}" for v in ticks if v <= end])
    right.set_xlim(left=0,right=end*1.06)
    right.set(xlabel="Extra prediction loss (nat/dim)",ylabel="Fraction of all resolved datasets",
              title="B   Cost of choosing by matrix loss",ylim=(0,1.04))
    right.legend(frameon=False,fontsize=8,loc="lower right")
    fig.suptitle(f"{cell['law'].capitalize()} / {cell['spectrum']} · p={cell['p']}, n={cell['n']} · {len(fs)} datasets",
                 x=.055,ha="left",fontsize=11,color="#444")
    if cell["law"] == "t6":
        left.set_title("A   Observed paired losses, CV minus OAS")
        fig.supxlabel("The t6 matrix-cost summaries are descriptive. Their variance can be infinite.",
                      fontsize=9,color="#444")
    for ax in (left,right):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.15)
    fig.savefig(out/"decision_cost.png",dpi=160)
    plt.close(fig)


def explain(archive, law, spectrum, p, n, rep, a, b):
    manifest = json.loads((archive/"manifest.json").read_text())
    if not 0 <= rep < manifest["datasets_per_cell"]:
        raise ValueError("repeat index outside archive")
    if a == b or not {a,b}.issubset(manifest["methods"]):
        raise ValueError("choose two distinct archived methods")
    i = next((i for i,c in enumerate(manifest["cells"])
              if (c["law"],c["spectrum"],c["p"],c["n"]) == (law,spectrum,p,n)),None)
    if i is None:
        raise ValueError("requested condition is absent from archive")
    with np.load(archive/"raw.npz") as raw:
        grid = raw["grid"]
        fi,si,fc,sc = oracle_cost(raw["grid_fro"][i,rep:rep+1],raw["grid_score"][i,rep:rep+1])
        idx = [manifest["methods"].index(name) for name in (a,b)]
        f,s,alpha = [raw[k][i,rep,idx] for k in ("fro","score","alpha")]
    valid,flip,fmargin,smargin = flip_cost(f[:1],f[1:],s[:1],s[1:])
    def scalar(x):
        return float(x) if np.isfinite(x) else "infinite"
    return {"condition":manifest["cells"][i],"repeat":rep,"seed":manifest["seed"],
            "methods":{name:{"alpha":scalar(alpha[j]),"matrix":scalar(f[j]),"score_nat_per_dim":scalar(s[j])}
                       for j,name in enumerate((a,b))},
            "both_scores_infinite":bool(not valid[0]),"strict_reversal":bool(flip[0]),
            "pair_matrix_cost":scalar(fmargin[0]) if valid[0] else None,
            "pair_score_cost_nat_per_dim":scalar(smargin[0]) if valid[0] else None,
            "grid_matrix_alpha":scalar(grid[fi[0]]),"grid_score_alpha":scalar(grid[si[0]]),
            "grid_matrix_cost":scalar(fc[0]),"grid_score_cost_nat_per_dim":scalar(sc[0])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    report = commands.add_parser("report",help="summarize costs for every archived condition and method pair")
    report.add_argument("--out",type=Path,required=True)
    case = commands.add_parser("case",help="inspect a selected dataset and pair")
    case.add_argument("--law",default="gaussian")
    case.add_argument("--spectrum",default="spike")
    case.add_argument("--p",type=int,default=16)
    case.add_argument("--n",type=int,default=21)
    case.add_argument("--rep",type=int,default=0)
    case.add_argument("--a",default="OAS")
    case.add_argument("--b",default="CV")
    for sub in (report,case):
        sub.add_argument("--archive",type=Path,required=True)
    args=parser.parse_args()
    if args.command=="report":
        describe(args.archive,args.out)
        return
    try:
        record=explain(args.archive,args.law,args.spectrum,args.p,args.n,args.rep,args.a,args.b)
    except ValueError as err:
        parser.error(str(err))
    print(json.dumps(record,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
