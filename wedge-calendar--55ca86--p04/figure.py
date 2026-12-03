"""Draw the V3 validation figure from the exported tables (optional Matplotlib)."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np


def draw(folder, file):
    report=json.loads((folder/"stress-summary.json").read_text())
    grid=list(csv.DictReader((folder/"covariance-grid.csv").open()))
    fig,axes=plt.subplots(1,3,figsize=(13.5,4.7),width_ratios=[1.17,1.28,1.12])
    fig.subplots_adjust(left=.065,right=.98,bottom=.21,top=.76,wspace=.42)
    ink="#19364a"
    fig.suptitle("How much information survives an unlisted outage?",x=.065,y=.96,
                 ha="left",fontsize=19,fontweight="bold",color=ink)
    axes[0].set_title("The least informative outage",fontsize=12,loc="left",pad=14)
    gone=set(map(tuple,report["removed"]))
    for i,(name,start) in enumerate(zip("ABCD",report["frozen_switch"])):
        for t in range(1,6):
            treated=t>=start
            box=Rectangle((t-.5,i-.5),1,1,facecolor="#457b88" if treated else "#e1eaeb",
                          edgecolor="white",linewidth=1.8)
            axes[0].add_patch(box)
            if (name,t) in gone:
                axes[0].text(t,i,"×",ha="center",va="center",fontsize=21,
                             color="white" if treated else ink, fontweight="bold")
    axes[0].set(xticks=range(1,6),yticks=range(4),yticklabels=list("ABCD"),xlabel="Calendar period",
                xlim=(.5,5.5),ylim=(3.5,-.5),aspect="equal")
    axes[1].set_title("Minimum treatment information",fontsize=12,loc="left",pad=14)
    values=[report[k] for k in ("original_worst_information","unlisted_worst_information",
                                "combined_minimax_information")]
    labels=["Original 4 scenarios","95 unlisted outages","Replanned, all 99"]
    for y,(label,v,color) in enumerate(zip(labels,values,["#557988","#ba643b","#406d62"])):
        axes[1].barh(y,v,height=.32,color=color)
        axes[1].text(v+.6,y,f"{v:.2f}",va="center",fontsize=10,color=ink)
        axes[1].text(0,y-.28,label,va="center",fontsize=9,color=ink)
    axes[1].set(xlim=(0,31),ylim=(2.5,-.65),yticks=[],xlabel="Information (1 / variance)")
    axes[2].set_title("Actual interval coverage",fontsize=12,loc="left",pad=14)
    vals=np.array([100*float(row["exact_coverage"]) for row in grid]).reshape(3,3)
    axes[2].imshow(vals,cmap="YlGnBu",vmin=65,vmax=100)
    for (i,j),v in np.ndenumerate(vals):
        axes[2].text(j,i,f"{v:.1f}%",ha="center",va="center",color="white" if v>=85 else ink)
    axes[2].add_patch(Rectangle((1.51,.51),.98,.98,fill=False,ec="white",lw=2))
    axes[2].set(xticks=range(3),xticklabels=["0.55","0.80","1.00"],
                yticks=range(3),yticklabels=["0.01","0.08","0.25"],xlabel="True decay",ylabel="True ICC")
    for ax in axes:
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,labelsize=9)
    fig.text(.065,.065,"Left: dark = treated, × = missing.    Middle: the original rollout stays fixed in the first two rows.    "
             "Right: working ICC = 0.08, decay = 1.00.",fontsize=10,color=ink)
    fig.savefig(file,dpi=160)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("results",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    draw(a.results,a.output)
