"""Render a published sweep from its raw profile and condition tables."""
import argparse
import csv
import gzip
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def draw(directory, target):
    with (directory / "conditions.csv").open() as stream:
        rows = [{k:float(v) for k,v in r.items()} for r in csv.DictReader(stream)]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    palette = ["#18465d", "#277e87", "#9d5c12", "#b54729"]
    for color, r in zip(palette, (r for r in rows if r["n"]==1.33)):
        sigma = r["sigma_deg"]
        with gzip.open(directory / f"profiles/n1.33_sigma{sigma:.2f}.csv.gz") as stream:
            x,y = np.loadtxt(stream, skiprows=1, delimiter=",").T
        x -= r["true_deg"]
        left.plot(x, y/y.max(), label=f"{sigma:g}°", color=color)
        left.scatter(r["peak_deg"]-r["true_deg"], 1, color=color, s=17)
    left.axvline(0, color=".3", lw=0.8, ls=":")
    left.set(xlim=(-2,0.9), ylim=(0,1.08), xlabel="Angle relative to geometric bow (degrees)",
             ylabel="Flux relative to each profile maximum", title="Peak migration at n = 1.33")
    left.legend(title="Gaussian σ", frameon=False, fontsize=8)
    for idx, r in enumerate(rows):
        right.plot([idx,idx], [r["corrected_abs"],r["baseline_abs"]], color=".75")
    for col, color, label in (("baseline_abs","#18465d","Direct peak"),
                              ("corrected_abs","#b54729","Fold correction")):
        right.scatter(range(len(rows)), [r[col] for r in rows], s=24, color=color, label=label)
    right.set(yscale="log", xticks=[1.5,5.5,9.5,13.5], xticklabels=["1.30","1.33","1.36","1.40"],
              xlabel="True index (σ increases left to right within groups)",
              ylabel="Absolute refractive-index error", title="Paired inversions for all 16 conditions")
    right.legend(frameon=False, fontsize=8, loc="lower right")
    for ax in (left,right):
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(target, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    draw(args.directory, args.target)
