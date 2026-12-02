"""Optional publication figure, using the exported results as its only input."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "evidence/load-curves.csv").open() as file:
    rows = list(csv.DictReader(file))

plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none", "svg.hashsalt": "bucket-witness"})
fig, (left, conditional, right) = plt.subplots(1, 3, figsize=(12, 3.8), constrained_layout=True)
for budget, color, marker in zip((0, 2, 8, 32), ("#8d5270", "#bc5a27", "#227e75", "#304e88"), "osD^"):
    cut = [r for r in rows if int(r["budget"]) == budget]
    x = [float(r["load"]) for r in cut]
    conditional.plot(x, [float(r["miss_rate_given_feasible"]) for r in cut],
                     marker=marker, color=color, label=f"{budget} evictions")
    left.plot(x, [int(r["feasible_full_misses"]) / int(r["trials"]) for r in cut],
              marker=marker, color=color, label=f"{budget} evictions")
cut = [r for r in rows if int(r["budget"]) == 2]
x = [float(r["load"]) for r in cut]
for field, label, color, mark in (
        ("impossible_full", "Full graph impossible", "#253e65", "s"),
        ("early_stop_then_impossible", "Feasible at stop, impossible later", "#b45b2f", "o")):
    right.plot(x, [int(r[field]) / int(r["trials"]) for r in cut], color=color, marker=mark, label=label)
for ax, title in ((left, "Missed feasible graphs / all graphs"), (conditional, "Misses / feasible graphs"),
                  (right, "When failure occurs · budget 2")):
    ax.set(title=title, xlabel="Keys / total slots", ylim=(-0.035, 1.04))
    ax.set_xticks([x[0], x[2], x[-1]], ["37.5%", "50%", "62.5%"])
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(axis="y", color="#dddddd", linewidth=.7)
    ax.spines[["top", "right"]].set_visible(False)
    if ax is not conditional:
        ax.legend(frameon=False, fontsize=8)
left.set_ylabel("Fraction of indicated denominator")
fig.savefig(ROOT / "evidence/load-curves.svg", metadata={"Date": None})
