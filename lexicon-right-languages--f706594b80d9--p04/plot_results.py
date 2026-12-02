"""Optional: regenerate the publication figure from the measured CSV (Matplotlib)."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
by_condition = defaultdict(list)
with (BASE / "evidence/conditions.csv").open() as source:
    for row in csv.DictReader(source):
        by_condition[row["density"], int(row["shuffled_pct"])].append(float(row["bytes_saved_pct"]))

fig, ax = plt.subplots(figsize=(7.6, 4.0), layout="constrained")
levels = [0, 25, 50, 75, 100]
for density, label, color, marker in (("dense", "Shared stem prefixes", "#146756", "o"),
                                       ("spread", "Dispersed stem prefixes", "#8e4827", "s")):
    groups = [by_condition[density, x] for x in levels]
    ax.fill_between(levels, [min(g) for g in groups], [max(g) for g in groups], color=color, alpha=.16)
    ax.plot(levels, [mean(g) for g in groups], color=color, marker=marker, label=label, linewidth=2)
ax.set(xlabel="Stems selected for shuffling within each affix slot (%)",
       ylabel="File bytes saved vs. trie (%)", xticks=levels, yticks=range(65, 101, 5), ylim=(65, 100))
ax.grid(axis="y", color="#d4d7d5", linewidth=.7)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper right", frameon=False)
ax.set_title("Breaking up affix families reduces file savings", loc="left", weight="bold")
fig.savefig(BASE / "evidence/savings.png", dpi=155)
