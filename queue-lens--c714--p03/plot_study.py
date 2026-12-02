"""Optional research figure, using only the exported CSVs and Matplotlib."""
import argparse
import csv
import statistics
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import ticker


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def make_figure(evidence, output):
    runs = read(evidence / "study/replicates.csv")
    phases = read(evidence / "phases/phase-exposure.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), layout="constrained",
                             gridspec_kw={"width_ratios": [1.2, 1]})
    fig.patch.set_facecolor("white")
    labels = ("Poisson", "Renewal", "Alternating")
    left, right = axes
    arrival_color, clock_color = "#ad4023", "#256477"
    for i, condition in enumerate(("poisson", "renewal", "alternating")):
        rows = [r for r in runs if r["window"] == "primary" and r["condition"] == condition]
        for offset, name, color in ((.11, "arrival_busy", arrival_color), (-.11, "time_busy", clock_color)):
            values = [100 * float(r[name]) for r in rows]
            left.scatter(values, [i + offset] * len(values), s=12, color=color, alpha=.27)
            left.scatter(statistics.mean(values), i + offset, s=53, color=color,
                         label={"arrival_busy": "Arrival observations", "time_busy": "Clock time"}[name] if i == 0 else None)
    left.set_yticks(range(3), labels)
    left.set_xlabel("Server busy")
    left.set_title("Who sees a busy server?", loc="left", fontweight="bold")
    left.legend(loc="upper center", bbox_to_anchor=(.5, -.21), ncols=2, fontsize=8, frameon=False)
    right.set_title("Why the alternating load differs", loc="left", fontweight="bold")
    for i, phase in enumerate(("0", "1")):
        samples = [r for r in phases if r["phase"] == phase]
        for offset, name, color in ((.13, "arrival_weight", arrival_color), (-.13, "time_weight", clock_color)):
            share = 100 * statistics.mean(float(r[name]) for r in samples)
            right.barh(i + offset, share, height=.22, color=color)
            right.text(share + 2, i + offset, f"{share:.1f}%", va="center", fontsize=9)
    right.set_yticks([0, 1], ["High rate", "Low rate"])
    right.set_xlabel("Share of all arrivals or observation time")
    for ax in axes:
        ax.invert_yaxis()
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#9a9fa2")
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(-3, 105)
        ax.xaxis.set_major_locator(ticker.FixedLocator([0, 25, 50, 75, 100]))
        ax.xaxis.set_major_formatter(ticker.PercentFormatter(xmax=100, decimals=0))
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#e6e8e9", linewidth=.7)
    fig.savefig(output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    make_figure(args.evidence, args.output)
