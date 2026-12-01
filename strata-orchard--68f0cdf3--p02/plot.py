"""Optional publication figure; the experiment itself uses the standard library."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(source, target):
    with source.open() as f:
        rows = list(csv.DictReader(f))
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "svg.fonttype": "none",
                         "svg.hashsalt": "strata-orchard"})
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 3.05), layout="constrained")
    for ax, share, title in zip(axes, (0, .5, 1), ("Additive", "50% interaction", "Pure interaction")):
        subset = [r for r in rows if float(r["share"]) == share]
        for dim, color, shift in ((2, "#19695b", -.07), (8, "#b44b28", .07)):
            points = sorted((r for r in subset if int(r["d"]) == dim), key=lambda r: int(r["n"]))
            x = [i + shift for i in range(len(points))]
            y = [float(r["ratio"]) for r in points]
            lower = [v - float(r["ci_low"]) for v, r in zip(y, points)]
            upper = [float(r["ci_high"]) - v for v, r in zip(y, points)]
            ax.errorbar(x, y, yerr=[lower, upper], fmt="o", ms=4.5, color=color,
                        capsize=3, label=f"d = {dim}", zorder=3)
        theory = [float(r["theory_ratio"]) for r in points]
        ax.plot(range(len(points)), theory, "-", color="#444", lw=1.2, label="Theory")
        ax.set_xticks(range(len(points)), [r["n"] for r in points])
        ax.set_xlabel("Samples per estimate")
        ax.set_title(title, loc="left", fontweight="bold")
        ax.grid(axis="y", alpha=.2)
        ax.set_xlim(-.3, len(points)-.7)
        if share == 0:
            ax.set_yscale("log")
            ax.set_ylim(.00014, .11)
        elif share == .5:
            ax.set_ylim(.36, .82)
        else:
            ax.axhline(1, color="#555", ls="--", lw=.8)
            ax.set_ylim(.82, 1.55)
    axes[0].set_ylabel("Variance ratio (LHS / IID)")
    axes[1].legend(loc="upper right", fontsize=7, frameon=False)
    fig.savefig(target, metadata={"Date": None} if target.suffix == ".svg" else {})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.summary, args.output)
