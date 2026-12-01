"""Render percentile interval coverage by observed sample size and instrument phase."""
import csv
import math
from argparse import ArgumentParser
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def figure(summary):
    with summary.open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["method"] == "percentile"]
    sizes = sorted({int(row["n"]) for row in rows})
    if not sizes:
        raise ValueError("no percentile interval observations to plot")
    cols = min(2, len(sizes))
    nrows = math.ceil(len(sizes)/cols)
    fig, grid = plt.subplots(nrows, cols, squeeze=False, sharey=True,
                             figsize=(5.2 * cols, 3.8 * nrows + 0.3), layout="constrained")
    for ax, n in zip(grid.flat, sizes):
        selected = [r for r in rows if int(r["n"]) == n]
        baseline = [r for r in selected if float(r["width"]) == 0]
        positive = [r for r in selected if float(r["width"]) > 0]
        phases = sorted({float(r["phase"]) for r in positive})
        for i, phase in enumerate(phases or [0]):
            series = baseline + [r for r in positive if float(r["phase"]) == phase]
            points = sorted(series, key=lambda r: float(r["width"]))
            for metric, style, marker in (("latent", "-", "o"), ("rounded", "--", "^")):
                ax.errorbar([float(r["width"]) for r in points],
                            [float(r[metric + "_coverage"]) for r in points],
                            yerr=[float(r[metric + "_mcse"]) for r in points],
                            color=f"C{i%10}", linestyle=style, marker=marker, capsize=3,
                            label=f"{metric.capitalize()}, phase {phase:g}" if phases else metric.capitalize())
        ax.axhline(.95, color="0.4", linestyle=":", lw=1)
        ax.set(title=f"n = {n}", xlabel="Bin width (measurement units)", ylim=(-.025, 1.055))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.18)
        ax.legend(fontsize=8)
        ax.set_ylabel("Interval coverage")
    for unused in list(grid.flat)[len(sizes):]:
        unused.set_visible(False)
    fig.suptitle("Median interval coverage across measurement grids")
    return fig


def render(summary, destination):
    fig = figure(summary)
    fig.savefig(destination, dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("figure", type=Path)
    args = parser.parse_args()
    render(args.summary, args.figure)
