"""Draw the central coverage sweep from the exported aggregate CSV."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot(source, dest):
    with source.open() as file:
        rows = [r for r in csv.DictReader(file) if r["n"] == "128"]
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4), sharex=True, sharey=True, layout="constrained")
    styles = [("fixed", "#096b67", "o"), ("moving", "#a44d17", "s")]
    for rho, ax in zip([-.6, 0., .7, .95], axes.flat):
        selected = [r for r in rows if float(r["rho"]) == rho]
        ax.axhline(.95, color=".35", ls="--", lw=1, label="95% target")
        for method, c, marker in styles:
            series = sorted([r for r in selected if r["method"] in ("iid",method)],
                            key=lambda r: int(r["length"]))
            x = np.log2([int(r["length"]) for r in series])
            y = np.array([float(r["coverage"]) for r in series])
            bounds = np.array([[float(r[k]) for r in series] for k in ("wilson_low","wilson_high")])
            ax.errorbar(x,y, yerr=np.maximum(0, np.abs(bounds - y)), label=method.capitalize(),
                        color=c, marker=marker, ms=4, lw=1.6, capsize=2)
        ax.set_title(f"AR coefficient  {rho:+.2f}", loc="left", weight="bold", fontsize=11)
        ax.set(ylim=(0.15,1.04), xticks=list(range(6)), xticklabels=["1 (IID)","2","4","8","16","32"])
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", alpha=.17)
    axes[0,0].legend(loc="lower left",frameon=False)
    fig.supxlabel("Block length (observations)")
    fig.supylabel("Fraction of intervals covering the true mean")
    fig.suptitle("Bootstrap coverage in 128 consecutive observations", fontsize=16, weight="bold")
    fig.savefig(dest, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.summary,args.output)
