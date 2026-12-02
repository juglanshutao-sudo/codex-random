"""Optional publication plot. Run beside evidence/ using matplotlib 3.10.8."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from statistics import median, quantiles

root = Path(__file__).resolve().parent
with (root / "evidence" / "trials.csv").open(newline="") as f:
    rows = list(csv.DictReader(f))

with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10}):
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    fig.subplots_adjust(left=.20, right=.96, top=.82, bottom=.22)
    fig.suptitle("Clock conversion error across 64 paired trials", x=.20, ha="left", weight="bold")
    for j, (method, color, marker) in enumerate([("ols", "#30628e", "o"), ("ts", "#b34c16", "D")]):
        for i, condition in enumerate(["majority", "sparse", "clean"]):
            sample = [float(r["mae_ms"]) for r in rows if r["method"] == method and r["condition"] == condition]
            m = median(sample)
            cuts = quantiles(sample, n=20, method="inclusive")
            y = i + (.13 if j == 0 else -.13)
            ax.errorbar(m, y, xerr=[[m-cuts[0]], [cuts[-1]-m]], color=color, fmt=marker, capsize=3,
                        label=method.upper() if i == 0 else None)
    ax.set(yticks=[0, 1, 2], yticklabels=["24 / 40 delayed", "8 / 40 delayed", "Clean"],
           xscale="log", ylim=(-.5, 2.5), xlim=(.005, 95))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}"))
    ax.set_xlabel("Conversion MAE (ms, log scale)   ·   median and 5th–95th percentiles")
    ax.grid(axis="x", which="major", alpha=.22)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
    fig.savefig(root / "clock-error.png", dpi=140)
