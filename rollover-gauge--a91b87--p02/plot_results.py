"""Rebuild the optional report figure from the published summary CSV."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

base = Path(__file__).resolve().parent / "evidence"
with (base / "summary.csv").open(encoding="utf8") as f:
    rows = list(csv.DictReader(f))
matplotlib.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "rollover-gauge",
                            "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(1, 3, figsize=(9.8, 3.5), sharey=True)
for axis, mode in zip(axes, ("intermittent", "uniform", "sustained")):
    for method, style, marker, color in (("local", "--", "o", "#296289"),
                                         ("anchored", "-", "s", "#a3431f")):
        sel = sorted((r for r in rows if r["mode"] == mode and r["method"] == method
                      and r["rate"] == "4" and r["metric"] == "correct_single"),
                     key=lambda row: int(row["gap"]))
        x = [int(r["gap"]) for r in sel]
        y = [float(r["mean"]) for r in sel]
        axis.fill_between(x, [float(r["low95"]) for r in sel],
                          [float(r["high95"]) for r in sel], color=color, alpha=0.12)
        axis.plot(x, y, style, marker=marker, color=color, lw=1.8,
                  label="Two readings" if method == "local" else "With four-gap total")
    axis.set_title(mode.capitalize(), loc="left", fontweight="bold")
    axis.grid(axis="y", alpha=.2)
    axis.set_xticks([10,25,40,100])
    axis.set_xlabel("Sampling gap (minutes)")
    axis.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    axis.set_ylim(-.04,1.04)
axes[0].set_ylabel("Intervals uniquely recovered")
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
fig.tight_layout(rect=(0, .09, 1, 1))
fig.savefig(base / "recovery.svg", metadata={"Date": None}, bbox_inches="tight")
