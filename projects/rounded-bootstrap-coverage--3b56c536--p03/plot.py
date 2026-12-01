"""Render the two coverage targets for the prespecified measurement grid."""
import csv
from argparse import ArgumentParser
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def render(summary, destination):
    with summary.open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["method"] == "percentile"]
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.75), sharey=True)
    for ax, n in zip(axes, (15, 51)):
        selected = [r for r in rows if int(r["n"]) == n]
        for phase, metric, name, color, style, marker in (
                (0, "latent", "Latent, centered grid", "#178072", "-", "s"),
                (.2, "rounded", "Rounded, shifted grid", "#7257a8", "--", "^"),
                (.2, "latent", "Latent, shifted grid", "#b54122", "-", "o")):
            points = sorted((r for r in selected if float(r["phase"]) == phase or float(r["width"]) == 0),
                            key=lambda r: float(r["width"]))
            x = [float(r["width"]) for r in points]
            y = [float(r[f"{metric}_coverage"]) for r in points]
            errors = [float(r[f"{metric}_mcse"]) for r in points]
            ax.errorbar(x, y, yerr=errors, marker=marker, linestyle=style, color=color,
                        lw=2, label=name, capsize=3, markersize=5)
        ax.axhline(.95, color="#6b7076", linestyle=":", linewidth=1, zorder=0)
        ax.set(title=f"n = {n}", xlabel="Bin width (normal SD units)", xticks=[0, .5, 1, 2], ylim=(-.025,1.055))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.18)
    axes[0].set_ylabel("Interval coverage")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Percentile median interval coverage changes with grid alignment", fontsize=14, y=.98)
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(.5,.006))
    fig.subplots_adjust(top=.78, bottom=.25, left=.09, right=.98, wspace=.12)
    fig.savefig(destination, dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("figure", type=Path)
    args = parser.parse_args()
    render(args.summary, args.figure)
