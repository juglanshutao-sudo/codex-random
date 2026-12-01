"""Generate the registered experiment's figure from its raw CSV exports."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def make_figure(source, destination):
    rows, raw = read(source/"summary.csv"), read(source/"events.csv")
    settings = json.loads((source/"settings.json").read_text(encoding="utf-8"))
    hours = settings["horizon_s"] / 3600
    shown = min(8.0, hours)
    endpoint = [r for r in rows if r["method"] == "endpoint"]
    split = [r for r in rows if r["method"] == "split"]
    steps = [float(r["step_s"]) for r in endpoint]
    coarse = max(steps)
    labels = [f"{s:g}" for s in steps]
    ink, muted, orange, teal, paper = "#182f3a", "#536971", "#ad461d", "#00796c", "#faf8f1"
    plt.rcParams.update({"font.size": 11, "text.color": ink, "axes.labelcolor": muted,
                         "xtick.color": muted, "ytick.color": muted,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "axes.spines.bottom": False})
    fig = plt.figure(figsize=(12, 7.4), facecolor=paper)
    grid = fig.add_gridspec(2, 2, height_ratios=[0.85, 1.55], hspace=0.85, wspace=0.30,
                            left=0.09, right=0.96, bottom=0.13, top=0.78)
    fig.text(0.09, 0.936, "Switch Hour", size=30, weight="bold", color=ink)
    fig.text(0.09, 0.876, "How a thermostat simulation's clock changes its switching history", size=16)
    ax = fig.add_subplot(grid[0, :])
    ax.set_facecolor(paper)
    ax.set_title(f"Switches during the first {shown:g} hours  /  {coarse:g}-second step", loc="left", fontsize=14, weight="bold", pad=10)
    sample = [r for r in raw if float(r["step_s"]) == coarse]
    for y, key, mode, color in [(1, "observed_s", "endpoint", orange), (0, "observed_s", "split", teal)]:
        times = [float(r[key])/3600 for r in sample if r["method"] == mode and r[key] and float(r[key])/3600 <= shown]
        ax.hlines(y, 0, shown, color="#d3d8cf", lw=2)
        ax.vlines(times, y-0.22, y+0.22, color=color, lw=2.6)
    ax.set(yticks=[0, 1], yticklabels=["Split", "Endpoint"], xlim=(-0.005*shown, shown*1.005), xlabel="Elapsed time (hours)", ylim=(-0.42, 1.42))
    ax.tick_params(length=0)
    for col, field, title, unit in [
            (0, "events", "Detected switches", f"Count in {hours:g} hours"),
            (1, "energy_bias_kwh", "Energy bias", "Simulated minus reference (kWh)")]:
        ax = fig.add_subplot(grid[1, col])
        ax.set_facecolor(paper)
        ax.set_title(title, loc="left", fontsize=15, weight="bold", pad=12)
        points = range(len(steps))
        ax.grid(axis="y", color="#d8dfda", lw=0.8)
        for records, color, marker, label in [(endpoint, orange, "o", "Endpoint"), (split, teal, "s", "Split")]:
            ax.plot(points, [float(r[field]) for r in records], color=color, lw=2, marker=marker,
                    markersize=6, label=label, clip_on=False)
        ax.set(xticks=list(points), xticklabels=labels, xlabel="Step size (seconds)", ylabel=unit)
        ax.tick_params(length=0)
        ax.yaxis.set_major_locator(MaxNLocator(5, integer=field == "events"))
        if col == 0:
            ax.set_ylim(0, max(41, max(float(r[field]) for r in rows) * 1.1))
            ax.legend(loc="lower left", frameon=False, ncol=2, fontsize=10)
    fig.text(0.09, 0.035, "Fixed-mode exponential flow in both methods.  Reference uses closed-form cycle durations.",
             fontsize=10, color=muted)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=150, facecolor=paper)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--out", type=Path, default=Path("figures/switch-hour.png"))
    args = parser.parse_args()
    make_figure(args.data, args.out)
