"""Render the two empirical plots from the CSV results. Requires matplotlib."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("evidence"))
    parser.add_argument("--output", type=Path, default=Path("evidence/queue-glass.png"))
    args = parser.parse_args()
    paired = read(args.input / "paired.csv")
    tails = read(args.input / "tail-profile.csv")
    colors = ("#447383", "#9b4e21", "#463269")
    labels = ("Single · 60% load", "Single · 90% load", "Batches of 5 · 90% load")
    styles = ("o", "s", "D")
    fig, axes = plt.subplots(1, 2, figsize=(12.25, 6.25), gridspec_kw={"wspace": .35})
    fig.subplots_adjust(left=.075, right=.965, top=.735, bottom=.23)
    fig.patch.set_facecolor("#f6f4ef")
    for ax in axes:
        ax.set_facecolor("#f6f4ef")
        ax.spines[["right", "top"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#78746f")
        ax.grid(axis="y", color="#d8d5d0", lw=.7)
        ax.set_axisbelow(True)
        ax.tick_params(colors="#45423e", labelsize=9)
    ax = axes[0]
    for key, color, label, marker in zip(("single_60", "single_90", "batch5_90"), colors, labels, styles):
        rows = [r for r in paired if r["condition"] == key and r["policy"] == "predicted"
                and r["measure"] == "mean_flow"]
        xs = [float(r["signal"]) for r in rows]
        ys = [float(r["delta"]) for r in rows]
        ax.plot(xs, ys, label=label, color=color, marker=marker, markersize=4)
        ax.fill_between(xs, [float(r["ci_lo"]) for r in rows], [float(r["ci_hi"]) for r in rows],
                        color=color, alpha=.12)
    ax.axhline(0, lw=1, color="#333333")
    ax.set_xticks([-1, -.5, 0, .5, 1])
    ax.set_xlabel("Correlation of log true and predicted sizes", labelpad=10)
    ax.set_ylabel("Mean flow difference (time units)")
    ax.set_title("Cost of using predictions", loc="left", fontsize=14, pad=12, weight="bold")
    ax.legend(frameon=False, fontsize=8.4, loc="upper right")
    ax = axes[1]
    rows = [r for r in tails if r["condition"] == "batch5_90"]
    xs = [int(r["limit"]) for r in rows]
    for key, color, label, marker in zip(("fcfs", "oracle", "predicted"), ("#66615a", colors[0], colors[2]),
                                          ("First come, first served", "True-size SJF", "Predicted SJF · r = 0.5"), styles):
        ax.plot(xs, [100 * float(r[key]) for r in rows], label=label, color=color, marker=marker, markersize=4)
    ax.set_xscale("log", base=2)
    ax.set_xticks(xs, labels=xs)
    ax.yaxis.set_major_formatter(ticker.PercentFormatter(xmax=100, decimals=0))
    ax.set_xlabel("Waiting-time threshold (time units)", labelpad=10)
    ax.set_ylabel("Long jobs at or above threshold")
    ax.set_title("Waits in the largest service decile", loc="left", fontsize=14, pad=12, weight="bold")
    ax.legend(frameon=False, fontsize=8.4, loc="upper right")
    fig.text(.075, .925, "Queue Glass", fontsize=26, color="#322d2a", weight="bold")
    fig.text(.075, .855, "Finite, nonpreemptive queues  /  40 paired seeds  /  400 jobs per trace",
             fontsize=12, color="#55514b")
    fig.text(.075, .083, "Left: predicted minus FCFS. Bands are pointwise 95% paired bootstrap intervals.", fontsize=9.3)
    fig.text(.075, .047, "Right: batches of five at 90% load. Fractions are averaged over seeds; lines connect measured thresholds.", fontsize=9.3)
    fig.savefig(args.output, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    main()
