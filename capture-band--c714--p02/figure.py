"""Render the primary near-boundary teaching figure from the published CSV."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("image",type=Path)
    parser.add_argument("--n",type=int,default=8)
    args = parser.parse_args()
    cfg = json.loads((args.directory/"settings.json").read_text())
    with (args.directory/"coverage.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["n"] == str(args.n) and 0 < Fraction(r["p"]) <= .5]
    if not rows:
        parser.error("figure requires positive p at or below .5 for the selected n")
    fig, axes = plt.subplots(1,2,figsize=(9.6,4.1),layout="constrained",sharex=True)
    fig.suptitle(f"Bernoulli intervals near zero   ·   {args.n} trials",x=.015,ha="left",weight="bold",size=16)
    for ax,field,title in zip(axes,("coverage","expected_width"),("Coverage probability","Mean interval width")):
        for name,label,color,marker in [("ideal-bootstrap","Percentile","#aa3e26","o"),("wilson","Wilson score","#154d6d","s")]:
            chosen = [r for r in rows if r["method"]==name]
            ax.scatter([float(Fraction(r["p"])) for r in chosen],[float(r[field]) for r in chosen],
                       label=label,edgecolor=color,facecolor="none" if name=="wilson" else color,
                       marker=marker,s=56 if name=="wilson" else 23,linewidth=1.4)
        ax.set_title(title,loc="left",fontsize=12)
        ax.set_xscale("log")
        ax.set_xlabel("True proportion p  (log scale)")
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.2)
    axes[0].set_ylim(-.03,1.04)
    axes[0].axhline(float(Fraction(cfg["level"])),label="Nominal level",color="#666666",ls="--",lw=1)
    axes[0].legend(loc="lower right",fontsize=8)
    axes[1].set_ylim(bottom=0)
    fig.savefig(args.image,dpi=150)
    plt.close(fig)

if __name__ == "__main__":
    main()
