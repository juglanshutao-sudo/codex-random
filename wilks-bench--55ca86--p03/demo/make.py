"""Rebuild both example CSVs and the study figure from the archived trial data."""
import csv
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/"evidence"/"study"
OUT = ROOT/"demo"
with (SRC/"first_trials.csv").open() as f:
    records = list(csv.DictReader(f))
for cell, file in [("b60_m3_rho0.5", "measurements.csv"), ("b20_m3_rho1", "duplicates.csv")]:
    with (OUT/file).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["batch", "position", "reading"])
        for v in records:
            if v["cell"] == cell:
                w.writerow([v["batch"], v["position"], f"{math.floor(10*float(v['latent_uniform']))/10:.1f}"])

with (SRC/"rates.csv").open() as f:
    rates = list(csv.DictReader(f))
fig, axes = plt.subplots(1, 2, figsize=(10,4.8), layout="constrained")
panels = [
    (20, "20 batches × 3 repeats", [("pooled_raw", "All 60 rows"), ("batch_max_diagnostic","20-batch maximum*")]),
    (60, "60 batches × 3 repeats", [("pooled_raw","All 180 rows"),("batch_raw","One per batch"),("batch_upper","One per batch, cell upper edge")])
]
colors = ["#A64220", "#125277", "#217051"]
for ax, (n, title, series) in zip(axes, panels):
    ax.axhline(.95, label="95% requirement", color="#444", linestyle=":", linewidth=1.4)
    for index, (method, label) in enumerate(series):
        data = sorted((row for row in rates if row["margin"]=="uniform" and int(row["batches"])==n and int(row["repeats"])==3 and row["method"]==method), key=lambda row:float(row["rho"]))
        rate = [float(v["rate"]) for v in data]
        ax.errorbar([float(v["rho"]) for v in data], rate,
                    yerr=[[v-float(row["ci_low"]) for v,row in zip(rate,data)],
                          [float(row["ci_high"])-v for v,row in zip(rate,data)]],
                    marker=["o","s","^"][index], color=colors[index], label=label, capsize=3, linewidth=2)
    ax.set_title(title, loc="left", weight="bold")
    ax.set_xlabel("Within-batch correlation")
    ax.set_xticks([0,.5,1])
    ax.set_ylim(.55,1.015)
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="y", alpha=.16)
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    ax.spines[["top","right"]].set_visible(False)
axes[0].set_ylabel("Trials covering 95% of latent population")
fig.suptitle("How often does the upper limit cover the target?", fontsize=16, weight="bold")
fig.supxlabel("*20 batches cannot certify 95/95.  Bars show exact 95% Monte Carlo intervals; uniform marginal, 12,000 trials per point.", fontsize=8)
fig.savefig(OUT/"attainment.png", dpi=150)
