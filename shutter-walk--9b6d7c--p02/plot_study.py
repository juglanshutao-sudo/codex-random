"""Optional figure build. Requires matplotlib. Reads the archived experiment."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from model import crossing


def draw(summary, output):
    with summary.open() as f:
        data = {r["case"]:r for r in csv.DictReader(f)}
    fig, (ax, bx) = plt.subplots(1,2,figsize=(10.4,4.7),layout="constrained",
                                 gridspec_kw={"width_ratios":[1.28,1]})
    fig.suptitle("When does the covariance correction pay off?", fontsize=16, weight="semibold")
    teal, ochre = "#007768", "#a75919"
    xs = list(range(4,258))
    lower, upper = zip(*(crossing(x) for x in xs))
    ax.fill_between(xs, -1/3, 1, color="#e7f2ef")
    ax.fill_between(xs, [max(-1/3,l) for l in lower], [min(1,u) for u in upper], color="#fff0dd")
    ax.plot(xs, upper, color=ochre, lw=1.2)
    ax.plot(xs, lower, color=ochre, lw=1.2)
    ax.axhline(0,color="#6d7370",lw=.75,ls="--")
    ax.text(9,.02,"Single-step lower RMSE",color="#814110",fontsize=9, va="bottom")
    ax.text(32,.76,"CVE lower RMSE",color=teal,fontsize=9)
    for n in (9,65):
        ax.scatter([n]*2,[-1/3,.5],s=26,c="#263840",zorder=4,clip_on=False)
    ax.set(xscale="log",xlim=(4,257),ylim=(-1/3,1),xlabel="Frames in one track",
           ylabel=r"Reduced error  $(\sigma^2-D\tau/3)/(D\Delta t)$",
           title="Exact finite-track boundary")
    ax.set_xticks([4,9,17,33,65,129,257],labels=["4","9","17","33","65","129","257"])
    ax.minorticks_off()
    labels = ["cancel-short","cancel-long","full-short","full-long","noisy-short","noisy-long"]
    for y,key in enumerate(labels):
        r=data[key]
        center, left, right = (float(r[k]) for k in ("mse_gap","lo95","hi95"))
        color = teal if center > 0 else ochre
        bx.errorbar(center,y,xerr=[[center-left],[right-center]],fmt="o",ms=6,
                    color=color,capsize=3,lw=1.5)
        bx.plot(float(r["mse_gap_exact"]),y+0.16,"|",c="#263840",ms=8)
    bx.axvline(0,color="#5a6361",lw=1)
    bx.set(yticks=range(len(labels)),yticklabels=["Cancel · 9","Cancel · 65","Full · 9",
             "Full · 65","Noisy · 9","Noisy · 65"],ylim=(5.6,-.7),xlim=(-.76,.27),
           xlabel="MSE(single-step) − MSE(CVE)",title="Paired Monte Carlo estimates")
    bx.text(.0,-.19,"Whiskers: approximate 95% CI     Tick: exact value",
            transform=bx.transAxes,fontsize=8,color="#45514e")
    for axis in (ax,bx):
        axis.spines[["top","right"]].set_visible(False)
        axis.tick_params(labelsize=9)
        axis.title.set_fontsize(11)
    fig.savefig(output,dpi=150,bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("summary",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    draw(args.summary,args.output)
