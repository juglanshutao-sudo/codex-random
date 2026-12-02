"""Draw a static audit sheet from the experiment's exported per-line cells."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm


def render(source, destination):
    with source.open() as f:
        rows = list(csv.DictReader(f))
    def field(method, name):
        return np.array([float(r[name]) for r in rows if r["method"] == method]).reshape(-1,6)
    names = [r["scenario"] for r in rows if r["method"] == "borrow" and r["line"] == "1"]
    cov = field("borrow","lower")
    ratio = field("borrow","width") / field("newcombe","width")
    fig, axes = plt.subplots(1,2,figsize=(9.2,10.9),sharey=True)
    fig.subplots_adjust(left=.27,right=.97,top=.90,bottom=.13,wspace=.15)
    fig.suptitle("Borrowing across six production lines",x=.02,y=.98,ha="left",fontsize=20,weight="bold")
    fig.text(.02,.945,"Fixed synthetic designs   /   20,000 joint trials per row   /   Each column is a separate target",size=10)
    for ax, values, title, cmap, norm, bar_label in [
        (axes[0],cov,"Coverage lower bound","RdBu",TwoSlopeNorm(.93,vmin=0,vmax=1),"Split at 0.93"),
        (axes[1],ratio,"Mean width / Newcombe","RdBu_r",TwoSlopeNorm(.92,vmin=min(.65,ratio.min()),vmax=max(1.15,ratio.max())),"Split at 0.92")]:
        pic = ax.imshow(values,aspect="auto",cmap=cmap,norm=norm,interpolation="nearest")
        ax.set_title(title,fontsize=12,pad=10)
        ax.set_xticks(range(6),[str(i) for i in range(1,7)])
        ax.set_xlabel("Production line")
        ax.tick_params(length=0)
        for boundary in [8.5,17.5,26.5]:
            ax.axhline(boundary,color="#222222",lw=1.4)
        cb = fig.colorbar(pic,ax=ax,orientation="horizontal",fraction=.045,pad=.075)
        cb.set_label(bar_label,fontsize=9)
    axes[0].set_yticks(range(len(names)),[s.replace("-","  ") for s in names],fontsize=8)
    fig.text(.02,.025,"Left: one-sided, simultaneous 95% bounds across 168 cells.  Right: per-cell width ratios; the decision uses the overall ratio.",size=8)
    fig.savefig(destination,dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    render(args.source,args.destination)
