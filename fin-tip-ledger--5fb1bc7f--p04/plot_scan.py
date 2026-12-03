"""Optional matplotlib figure; inputs are the actual exported sweep CSVs."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

INK, GRAY, COOL, WARM = "#172c38", "#52646a", "#145377", "#923b20"


def read_scan(path):
    with (path/"models.csv").open() as f:
        rows = list(csv.DictReader(f))
    return [{k:float(v) if k!="condition" else v for k,v in r.items()} for r in rows]


def matrix(axis, rows, ratio):
    m = sorted({r["mL"] for r in rows})
    bis = sorted({r["Bi_side"] for r in rows})
    values = {(r["mL"],r["Bi_side"]):100*r["err_corrected"] for r in rows if r["tip_to_side_h"]==ratio}
    def code(e):
        return 0 if e < -1 else 2 if e > 1 else 1
    classes = [[code(values[x,b]) for x in m] for b in bis]
    axis.imshow(classes,cmap=ListedColormap(["#cae2ef","#f1f1ea","#f6d6bd"]),vmin=0,vmax=2,aspect="auto")
    for j,b in enumerate(bis):
        for i,x in enumerate(m):
            v = values[x,b]
            sign = "+" if v>0 else "−"
            label = f"{sign}{abs(v):.2f}" if abs(v)>=.005 else f"{sign}{abs(v):.0e}"
            axis.text(i,j,label,ha="center",va="center",fontsize=10,color=INK)
    axis.set_xticks(range(len(m)),[f"{i:g}" for i in m])
    axis.set_yticks(range(len(bis)),[f"{b:g}" for b in bis])
    axis.set_ylabel("Bi",rotation=0,labelpad=13)
    axis.set_xlabel("mL")
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.tick_params(length=0,pad=5)
    axis.set_title(f"Tip / side coefficient = {ratio:g}",loc="left",fontsize=13,pad=9)


def atlas(rows):
    fig, axes = plt.subplots(2,2,figsize=(10,6.5))
    fig.subplots_adjust(top=.78,bottom=.16,left=.095,right=.965,hspace=.86,wspace=.28)
    for a,ratio in zip(axes.flat,[0,.25,1,4]):
        matrix(a,rows,ratio)
    fig.text(.065,.93,"When the corrected length misses",size=23,weight="bold",color=INK)
    fig.text(.065,.866,"Base heat-rate error (%) versus the convective-tip solution at 60 registered conditions.",size=11,color=GRAY)
    fig.text(.065,.042,"Blue: below −1%      Gray: within ±1%      Orange: above +1%",size=10,color=GRAY)
    return fig


def alternatives(rows, directory):
    fig,axes = plt.subplots(1,3,figsize=(13.5,4.5),layout="constrained")
    ratios=[0,.25,1,4]
    for j,method in enumerate(["adiabatic","corrected"]):
        counts = [sum(abs(r["err_"+method])>.01 for r in rows if r["tip_to_side_h"]==t) for t in ratios]
        axes[0].bar([i-.17+j*.34 for i in range(4)],counts,.32,label=method,color=[COOL,WARM][j])
    axes[0].set(xticks=range(4),xticklabels=ratios,ylabel="Cases above 1% (out of 15)",xlabel="Tip / side coefficient")
    axes[0].legend(fontsize=8)
    for t in ratios:
        selected=[r for r in rows if r["Bi_side"]==.05 and r["tip_to_side_h"]==t]
        axes[1].plot([r["mL"] for r in selected],[100*r["err_corrected"] for r in selected],"o-",label=f"{t:g}")
    axes[1].set(xlabel="mL",ylabel="Signed corrected error (%)")
    axes[1].legend(title="Tip / side",fontsize=7)
    sample=next(r for r in rows if r["condition"]=="C12")
    axes[2].scatter([sample[k] for k in ["q_robin_W","q_adiabatic_W","q_corrected_W"]],[2,1,0],
                    s=110,color=[INK,COOL,WARM])
    axes[2].set(yticks=[0,1,2],yticklabels=["Corrected","Adiabatic","Robin"],xlabel="Base heat rate (W)",xlim=(0,4),ylim=(-.6,2.6))
    for ax,title in zip(axes,["Threshold count","Bi = 0.05 section","Condition C12"]):
        ax.set_title(title,loc="left",fontsize=13)
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(directory/"alternatives.png", dpi=120)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description="从 models.csv 重建研究图")
    p.add_argument("sweep",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--alternatives",action="store_true")
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    rows=read_scan(args.sweep)
    plt.rcParams.update({"font.family":"DejaVu Sans","text.color":INK,"axes.labelcolor":GRAY,"xtick.color":GRAY,"ytick.color":GRAY})
    atlas(rows).savefig(args.out/"corrected-error-atlas.png",dpi=145)
    if args.alternatives:
        alternatives(rows,args.out)
