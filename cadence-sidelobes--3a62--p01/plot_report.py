"""Render two experiment endpoints from exported CSV and JSON."""
import argparse
from pathlib import Path
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COLORS = {"alternating": "#a65229", "random": "#6a7293", "selected": "#006858"}


def render(source, target):
    summary = json.loads((source / "summary.json").read_text())
    waves = {name: [] for name in COLORS}
    with (source / "windows.csv").open() as stream:
        for row in csv.DictReader(stream):
            if row["group"] == "0":
                waves[row["schedule"]].append([float(row["cycles_per_tick"]), float(row["window_power"])])
    fig, (window, effect) = plt.subplots(2, figsize=(8.3, 6.7), gridspec_kw={"height_ratios":[1.2, 1]})
    fig.subplots_adjust(left=.18, right=.94, top=.89, bottom=.11, hspace=.65)
    fig.suptitle("Sampling window and paired frequency recovery", x=.08, y=.975,
                 ha="left", weight="bold", fontsize=18)
    for name, rows in waves.items():
        frequency, power = np.asarray(rows).T
        window.plot(frequency, power, color=COLORS[name], lw=1.3, label=name.title())
    window.set(xlim=(0, .5), ylim=(0, max(max(r[1] for r in rows) for rows in waves.values())*1.1),
               xlabel="Frequency offset (cycles per tick)", ylabel="Window power")
    window.set_title("A   Frequency window of design group 1", loc="left", fontsize=12, weight="bold")
    window.legend(ncol=3, frameon=False, fontsize=9, loc="upper left")
    effect.set_title("B   Change in recovery rate with the selected schedule", loc="left", fontsize=12, weight="bold")
    effect.axvline(0, color="#3e4548", lw=1, ls="--")
    yticks, labels, points = [], [], []
    for s, (scenario, heading) in enumerate([("complete", "Complete"), ("skip19", "19 skipped")]):
        for j, base in enumerate(["alternating", "random"]):
            item = summary["paired_comparisons"][scenario][base]
            y = 3-s*2-j
            lo, hi = np.asarray(item["paired_95"])*100
            val = item["difference"]*100
            points.extend((lo, hi))
            effect.plot([lo, hi], [y, y], lw=2.2, color=COLORS[base], solid_capstyle="round")
            effect.scatter(val, y, c=COLORS[base], s=40, zorder=3)
            yticks.append(y)
            labels.append(f"{heading}\nvs. {base}")
    effect.set(yticks=yticks, yticklabels=labels, ylim=(-.55,3.55),
               xlim=(min(0,min(points))-2,max(0,max(points))+2),
               xlabel="Difference in percentage points (paired 95% intervals)")
    for ax in (window, effect):
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y" if ax is window else "x", color="#dbe4e1", lw=.7)
        ax.set_axisbelow(True)
    fig.savefig(target, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.source, args.output)
