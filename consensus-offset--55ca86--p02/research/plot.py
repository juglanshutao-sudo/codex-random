"""Render the published plot from the recorded rates table. Requires matplotlib."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("rates", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
with args.rates.open(encoding="utf-8") as src:
    rows = list(csv.DictReader(src))
methods = [("mean_in", "Mean, all labs", "#235381", "o"),
           ("mean_out", "Mean, leave one out", "#a04224", "s"),
           ("median_in", "Median, all labs", "#50794b", "^"),
           ("median_out", "Median, leave one out", "#845f97", "D"),
           ("external", "External target", "#333333", "x")]
panels = [("False alarms", "No lab shifted", lambda r: int(r["shifted_labs"]) == 0 and r["metric"] == "false_alarm"),
          ("Missed shifts", "One lab at +2.5 SD", lambda r: r["shifted_labs"] == "1" and r["metric"] == "miss"),
          ("Missed shifts", "Every lab at +2.5 SD", lambda r: r["n"] == r["shifted_labs"] and r["metric"] == "miss")]
fig, axes = plt.subplots(1, 3, figsize=(10.6, 4))
for ax, (title, subtitle, condition) in zip(axes, panels):
    for method, label, color, marker in methods:
        sample = [r for r in rows if r["method"] == method and condition(r)]
        ax.errorbar([int(r["n"]) for r in sample], [float(r["rate"]) for r in sample],
                    yerr=[1.96*float(r["mcse_rounds"]) for r in sample], color=color,
                    label=label, marker=marker, markersize=4.5, linewidth=1.3, capsize=2, alpha=.95)
    ax.set_title(title+"\n"+subtitle, loc="left", fontsize=12)
    ax.set_ylim(0, .10 if ax is axes[0] else 1)
    ax.set_xticks([5,10,20,30]); ax.set_xlabel("Laboratories per round")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=.2)
axes[0].set_ylabel("Per-laboratory event rate")
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(.5,.20), ncol=3, frameon=False, fontsize=9)
fig.text(.5,.035,"20,000 paired rounds per setting. Bars: ±1.96 Monte Carlo SE, clustered by round. Warning at |score| ≥ 2.",
         ha="center",fontsize=9)
fig.subplots_adjust(bottom=.33, top=.84, left=.075,right=.98, wspace=.33)
fig.savefig(args.output, dpi=165, bbox_inches="tight")
