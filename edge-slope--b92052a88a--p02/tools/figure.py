"""Render the study's two-panel figure from archived numeric results."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,default=Path("evidence/study"))
    parser.add_argument("--out",type=Path,default=Path("evidence/edge-risk.png"))
    args = parser.parse_args()
    def subset(name):
        with (args.data/name).open() as file:
            return [r for r in csv.DictReader(file) if float(r["a"])==.55 and
                    float(r["target"])==1. and r["band"]=="k9"]
    with (args.data/"summary.json").open() as file:
        crossover = json.load(file)["post_review_sparse_endpoint_iid_crossover_sigma"]
    weights, records = subset("weights.csv"),subset("results.csv")
    fig, axes = plt.subplots(1,2,figsize=(10.6,4.6),layout="constrained")
    fig.set_facecolor("#f8f7f2")
    colors = {"local-1":"#086477","local-2":"#be512e","secant":"#585668"}
    labels = {"local-1":"Local linear","local-2":"Local quadratic","secant":"Two-point secant"}
    for ax in axes:
        ax.set_facecolor("#f8f7f2")
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["left","bottom"]].set_color("#989b95")
        ax.grid(axis="y",color="#dfdfd7",zorder=0)
        ax.tick_params(labelsize=9)
    ax = axes[0]
    for method, mark, width in (("local-1","o",1.6),("local-2","x",2.8)):
        data = [r for r in weights if r["method"]==method and float(r["x"])>=.5]
        x = [float(r["x"]) for r in data]
        y = [float(r["derivative_weight"]) for r in data]
        ax.vlines(x,0,y,color=colors[method],lw=width,alpha=.65)
        ax.plot(x,y,mark,color=colors[method],label=labels[method],ms=6)
    ax.axhline(0,color="#585951",lw=.8)
    ax.set(xlabel="Sample position x",ylabel="Derivative weight (per x unit)",xlim=(.49,1.025))
    ax.set_title("A   Which samples move the slope?",loc="left",fontsize=12,pad=12)
    ax.legend(frameon=False,loc="upper left",fontsize=9)
    ax=axes[1]
    for method,color in colors.items():
        data = [r for r in records if r["method"]==method and float(r["sigma"])>0]
        # Conditional risk is quadratic in noise amplitude. Mark only planned levels.
        s = np.geomspace(.005,.25,200)
        bias,gain = float(data[0]["bias"]),float(data[0]["gain"])
        ax.plot(s,bias**2+(s*gain)**2,color=color,label=labels[method])
        ax.scatter([float(r["sigma"]) for r in data],[float(r["mse"]) for r in data],
                   color=color,s=23,zorder=3)
    ax.axvline(crossover, color="#525953",ls=":",lw=1.2,zorder=0)
    ax.text(crossover*1.05,4.2,f"Linear = quadratic\nσ = {crossover:.4f}",ha="left",va="top",fontsize=8,color="#404940")
    ax.set(xscale="log",yscale="log",xlabel="Response noise SD",ylabel="Slope mean squared error")
    ax.set_xticks([.005,.02,.08,.25],[".005",".02",".08",".25"])
    ax.set_title("B   Which estimate has lower error?",loc="left",fontsize=12,pad=12)
    ax.legend(frameon=False,fontsize=9)
    fig.suptitle("Derivative risk at the sparse right edge\n33 sites  ·  a = .55  ·  target = 1  ·  9 nearest  ·  independent Gaussian noise",fontsize=14,fontweight="bold",
                 ha="left",x=.004)
    fig.savefig(args.out,dpi=160,facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    main()
