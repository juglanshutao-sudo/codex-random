"""Draw the shared-scale power figure from the trial summaries."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(source, out):
    with source.open() as f:
        rows = list(csv.DictReader(f))
    colors = {"cross":"#2550a5", "reuse":"#ac360f", "blocks":"#06705e"}
    labels = {"cross":"Split and swap", "reuse":"Full-stream region", "blocks":"Full-stream blocks"}
    fig, axes = plt.subplots(1,2,figsize=(8,3.8), sharey=True, layout="constrained")
    for ax,budget in zip(axes, ["48","120"]):
        for key in colors:
            series = [r for r in rows if (r["budget"],r["cohort"],r["method"]) == (budget,"2",key)]
            x = [int(r["gap"]) for r in series]
            y, lo, hi = ([float(r[k]) for r in series] for k in ["rate","lo95","hi95"])
            ax.fill_between(x,lo,hi,color=colors[key],alpha=.10)
            ax.plot(x,y,marker="o",label=labels[key],color=colors[key])
        ax.axhline(.8,linestyle="--",color=".50",linewidth=1)
        ax.set(title=f"{budget} expected signal photons", xticks=[4,6,8,10,12],
               xlabel="Peak separation (bins)", ylim=(-.02,1.04))
        ax.spines[["top","right"]].set_visible(False)
    axes[0].set_ylabel("Detection probability")
    axes[1].legend(loc="lower right",frameon=False,fontsize=8)
    fig.savefig(out, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("rates",type=Path)
    cli.add_argument("figure",type=Path)
    args = cli.parse_args()
    plot(args.rates,args.figure)
