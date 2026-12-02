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
    if not rows:
        raise ValueError("empty summary")
    shares = sorted({float(r["share"]) for r in rows})
    dimensions = sorted({int(r["d"]) for r in rows})
    colors = ["#19695b", "#b44b28", *plt.get_cmap("tab10").colors]
    fig, axes = plt.subplots(1, len(shares), figsize=(3.1 * len(shares), 3.05),
                             layout="constrained", squeeze=False)
    for ax, share in zip(axes[0], shares):
        subset = [r for r in rows if float(r["share"]) == share]
        budgets = sorted({int(r["n"]) for r in subset})
        positions = {n: i for i, n in enumerate(budgets)}
        for di, dim in enumerate(dimensions):
            points = sorted((r for r in subset if int(r["d"]) == dim),
                            key=lambda r: int(r["n"]))
            if not points:
                continue
            offset = .22 * ((di + .5) / len(dimensions) - .5)
            x = [positions[int(r["n"])] + offset for r in points]
            color = colors[di % len(colors)]
            low, high = ([float(r[key]) for r in points] for key in ("ci_low", "ci_high"))
            ax.vlines(x, low, high, color=color, linewidth=1.3)
            for limit in (low, high):
                ax.scatter(x, limit, marker="_", s=23, color=color)
            dots = ax.scatter(x, [float(r["ratio"]) for r in points], s=21, color=color,
                              label=f"d = {dim}", zorder=3)
            dots.set_gid(f"estimates-s{share:g}-d{dim}")
        theory = {int(r["n"]): float(r["theory_ratio"]) for r in subset}
        ax.plot(range(len(budgets)), [theory[n] for n in budgets], color="#444",
                lw=1.2, marker="x", ms=4, label="Theory")
        ax.set_xticks(range(len(budgets)), list(map(str, budgets)))
        ax.set_xlim(-.4, len(budgets) - .6)
        ax.set_xlabel("Samples per estimate")
        title = {0: "Additive", 1: "Pure interaction"}.get(share, f"{100*share:g}% interaction")
        ax.set_title(title, loc="left", fontweight="bold")
        ax.grid(axis="y", alpha=.2)
        if share == 0:
            ax.set_yscale("log")
        if share == 1:
            ax.axhline(1, color="#555", ls="--", lw=.8)
        ax.margins(y=.13)
    axes[0, 0].set_ylabel("Variance ratio (LHS / IID)")
    handles = {}
    for ax in axes[0]:
        artists, labels = ax.get_legend_handles_labels()
        handles.update(zip(labels, artists))
    fig.legend(handles.values(), handles.keys(), loc="outside lower center",
               ncols=min(len(handles), 8), fontsize=7, frameon=False)
    fig.savefig(target, metadata={"Date": None} if target.suffix == ".svg" else {})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.summary, args.output)
