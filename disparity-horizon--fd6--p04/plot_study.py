"""Optional figure renderer: python plot_study.py counts.csv figure.png"""
import argparse
import csv
from itertools import groupby
from pathlib import Path
from statistics import mean
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def render(path, destination):
    with Path(path).open() as f:
        rows = [row for row in csv.DictReader(f) if row["noise"] == "nominal"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.15), constrained_layout=True)
    blue, ochre = "#194f76", "#a9471d"
    ax = axes[0]
    for method, color, marker in (("inverse", blue, "o"), ("delta", ochre, "s")):
        chosen = sorted((row for row in rows if row["method"] == method and float(row["h"]) == 0),
                        key=lambda row: float(row["r"]))
        x, y = [], []
        for r, group in groupby(chosen, key=lambda row: float(row["r"])):
            x.append(r)
            y.append(mean(int(row["hit"])/int(row["n"]) for row in group))
        ax.plot(x,y,"-"+marker,label=method,color=color)
    ax.axhline(.95,ls=":",lw=1,color=".3",label="95% target")
    ax.set(ylabel="Unconditional coverage",title="Continuous observations")
    ax.legend(fontsize=9)
    ax = axes[1]
    first_seed = rows[0]["seed"]
    chosen = [row for row in rows if row["seed"]==first_seed and row["method"]=="inverse" and float(row["h"])==0]
    x = [float(row["r"]) for row in chosen]
    ax.stackplot(x,*[[float(row["oracle_"+k]) for row in chosen] for k in ("finite","unbounded","empty")],
                 labels=["Finite","Unbounded","Empty"], colors=["#245e79","#e0a750","#842f2f"],alpha=.95)
    ax.set(ylabel="Oracle probability",title="Inverse interval shape")
    ax.legend(fontsize=9)
    for ax in axes[:2]:
        ax.set_xscale("log",base=2)
        ax.set_xticks(x, labels=[f"{v:g}" for v in x])
        ax.set(xlabel="True disparity / noise SD",ylim=(0,1.04))
    ax=axes[2]
    for method,color,marker in (("inverse",blue,"o"),("expanded",ochre,"s")):
        chosen=sorted((row for row in rows if row["seed"]==first_seed and row["method"]==method
                       and float(row["h"])>0 and float(row["r"])==2), key=lambda row:float(row["h"]))
        x,low,high=[],[],[]
        for h,group in groupby(chosen,key=lambda row:float(row["h"])):
            rates = [float(row["oracle_hit"]) for row in group]
            x.append(h)
            low.append(min(rates))
            high.append(max(rates))
        ax.fill_between(x,low,high,color=color,alpha=.16)
        ax.plot(x,low,"-"+marker,color=color,label=method)
        ax.plot(x,high,"--",color=color,lw=1.)
    ax.set_xscale("log",base=2)
    ax.set_xticks(x,labels=[f"{v:g}" for v in x])
    ax.set(xlabel="Rounding step / noise SD",ylabel="Oracle coverage",title="Range over four phases",ylim=(0,1.04))
    ax.legend(fontsize=9)
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.15)
    fig.savefig(destination,dpi=155)
    plt.close(fig)

if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts")
    parser.add_argument("figure")
    args = parser.parse_args()
    render(args.counts,args.figure)
