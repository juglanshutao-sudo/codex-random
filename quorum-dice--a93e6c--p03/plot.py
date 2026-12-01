"""Render the primary comparison from saved integer counts (optional Matplotlib)."""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

base = Path(__file__).parent / "evidence"
stops = defaultdict(Counter)
with (base / "first_hits.csv").open() as source:
    for row in csv.DictReader(source):
        if row["result"] == "confirm":
            stops[int(row["true_K"]), row["rule"]][int(row["draw"])] += Fraction(
                int(row["complete_orders"]), int(row["total_orders"]))
fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.8), layout="constrained")
styles = [("fixed", "One look", "#456483", "--"), ("peek", "Repeated tail", "#b64426", "-"),
          ("lr", "Sequential LR", "#10766d", "-.")]
for ax, k, title in zip(axes, [12, 16], ["Tied box  ·  12 blue of 24", "Majority box  ·  16 blue of 24"]):
    for rule, label, color, style in styles:
        prob = Fraction(0)
        y = []
        for draw in range(25):
            prob += stops[k, rule][draw]
            y.append(float(prob))
        ax.step(range(25), y, where="post", label=label, color=color, ls=style, lw=2.2)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_xlabel("Tickets read")
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 4))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.spines[["right", "top"]].set_visible(False)
    ax.grid(axis="y", alpha=.2)
axes[0].set_ylabel("Chance already confirmed early")
axes[0].set_ylim(-.007, .20)
axes[0].set_yticks([0, .05, .10, .15, .20])
axes[1].set_ylim(-.04, 1.04)
axes[0].axhline(.05, color="#555555", lw=1, ls=":")
axes[0].text(.5, .054, "5% risk limit", color="#555555", fontsize=9)
axes[1].legend(frameon=False, loc="upper left")
fig.savefig(base / "first-hits.png", dpi=140)
