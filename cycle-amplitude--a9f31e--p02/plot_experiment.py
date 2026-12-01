"""Render the two diagnostics from a completed experiment directory."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    data = rows(args.results / "summary.csv")
    trace = rows(args.results / "example" / "trace.csv")
    fig, axs = plt.subplots(2,1,figsize=(8,6.5),height_ratios=(1.3,1),
                           layout="constrained")
    ax = axs[0]
    colors = ["#155f83","#bd540b","#227657"]
    for label,color,marker in zip(("two-tone","overloads","drifting"),colors,("o","s","^")):
        points = [d for d in data if d["case"]==label and d["m"]=="5" and d["step_mpa"]!="0"]
        x = [float(d["step_mpa"]) for d in points]
        ax.fill_between(x,[float(d["min_ratio"]) for d in points],
                        [float(d["max_ratio"]) for d in points],color=color,alpha=.1)
        ax.plot(x,[float(d["median_ratio"]) for d in points],marker=marker,
                color=color,label=label,linewidth=2)
    ax.axhline(1,color="0.3",ls="--",lw=1)
    ax.set(xscale="log",yscale="log",xlabel="Quantizer spacing (MPa)",
           ylabel="Measured / raw proxy",xticks=x,xticklabels=[str(i) for i in x])
    ax.set_title("Fifth-power proxy across 24 histories per condition",loc="left",weight="bold")
    ax.legend(ncols=3,frameon=False,fontsize=9)
    ax.set_axisbelow(True)
    ax.grid(axis="y",alpha=.18)
    ax = axs[1]
    t = [int(d["sample"]) for d in trace]
    ax.plot(t,[float(d["raw_mpa"]) for d in trace],label="Raw",color="#155f83",alpha=.82)
    ax.step(t,[float(d["measured_mpa"]) for d in trace],where="mid",label="5 MPa spacing",color="#bd540b",lw=1.2)
    ax.set(xlabel="Sample index",ylabel="Stress (MPa)",xlim=(0,511))
    ax.set_title("Drifting mean with small reversals  ·  seed 0",loc="left",weight="bold")
    ax.legend(ncols=2,frameon=False,fontsize=9)
    for ax in axs:
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(args.output,dpi=160,facecolor="white")


if __name__ == "__main__":
    main()
