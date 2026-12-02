"""Render the 100 m section of the raw study tables. Optional dependency: matplotlib."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter


def collect(path):
    with path.open() as f:
        return [r for r in csv.DictReader(f) if float(r["span_m"]) == 100]


def render(study, output):
    samples = collect(study / "sweep.csv")
    roots = collect(study / "crossings.csv")
    fig, ax = plt.subplots(figsize=(9.0, 5.6), layout="constrained")
    fig.set_facecolor("#faf9f5")
    ax.set_facecolor(fig.get_facecolor())
    colors = ["#385d91", "#188070", "#8e517f", "#a24d2d"]
    for row, color in zip(roots, colors):
        e = row["resolution_ratio"]
        grid = [s for s in samples if s["resolution_ratio"] == e]
        ratios = [float(s["design_ratio"]) for s in grid]
        ax.plot(ratios, [100 * float(s["worst_rel_to_truth"]) for s in grid], color=color,
                label=f"Reading ±{100 * float(e):g}% of span", linewidth=1.7)
        if row == roots[0]:
            ax.plot(ratios, [100 * float(s["model_abs_rel"]) for s in grid],
                    color="#242625", label="Parabolic model bias", linewidth=2.8)
        # Position each marker by interpolation within the published grid bracket.
        left = next(s for s in grid if s["design_ratio"] == row["grid_lo"])
        right = next(s for s in grid if s["design_ratio"] == row["grid_hi"])
        r = float(row["root"])
        t = (r - float(row["grid_lo"])) / (float(row["grid_hi"]) - float(row["grid_lo"]))
        y = (1-t) * float(left["model_abs_rel"]) + t * float(right["model_abs_rel"])
        ax.scatter(r, y * 100, color=color, edgecolor="white", linewidth=1.1, zorder=4, s=50)
    ax.set_yscale("log")
    ax.set_yticks([.003, .01, .03, .1, .3, 1, 3, 10, 30, 100])
    ax.yaxis.set_major_formatter(FormatStrFormatter("%g"))
    ax.set(xlim=(.005, .30), ylim=(.002, 100), xlabel="Midspan sag / span",
           ylabel="Absolute error in horizontal tension (%)")
    ax.set_title("When does the parabolic approximation dominate?", loc="left",
                 fontsize=17, fontweight="bold", pad=15)
    ax.grid(axis="y", which="major", color="#d9d8d1", linewidth=.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower right", fontsize=9, framealpha=.97, ncols=1)
    fig.savefig(output, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=Path(__file__).parent / "evidence/v1")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    render(args.study, args.out)
