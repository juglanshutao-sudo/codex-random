"""Optional figure renderer. Run after generating the V1 and V3 tables."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root / "evidence/v3/summary.csv").open(encoding="utf-8") as source:
    rows = list(csv.DictReader(source))
with (root / "evidence/v1/summary.csv").open(encoding="utf-8") as source:
    primary = list(csv.DictReader(source))

fig, panels = plt.subplots(1, 2, figsize=(9.2, 3.9), gridspec_kw={"width_ratios": [1.35, 1]})
for axis in panels:
    axis.axhline(0, color="#344452", linewidth=1)
    axis.grid(axis="y", color="#dce4e6", linewidth=.7)
    axis.spines[["top", "right"]].set_visible(False)
    axis.set_xticks(range(4), ["1/8", "1/4", "1/2", "3/4"])
    axis.set_xlabel("Probability of a large item")
    axis.set_ylabel("Bins saved per 100 arrivals")
    axis.set_xlim(-.32, 3.32)
for order, offset, name, color, marker in [
    ("random", -.07, "Random order", "#056b78", "o"),
    ("small-first", .07, "Small items first", "#a04f1b", "s"),
]:
    selected = [r for r in primary if r["order"] == order]
    means = [float(r["mean_delta"]) for r in selected]
    low = [m - float(r["ci_low"]) for m, r in zip(means, selected)]
    high = [float(r["ci_high"]) - m for m, r in zip(means, selected)]
    panels[0].errorbar([i + offset for i in range(4)], means, yerr=[low, high],
                       fmt=marker, capsize=3, label=name, color=color)
panels[0].set_title("History-based reservations vs Best Fit", loc="left", fontsize=11, weight="bold")
panels[0].legend(frameon=False, fontsize=8, loc="upper left")

one_order = [r for r in rows if r["order"] == "random"]
means = [float(r["mean_history_gain"]) for r in one_order]
low = [m - float(r["ci_low"]) for m, r in zip(means, one_order)]
high = [float(r["ci_high"]) - m for m, r in zip(means, one_order)]
panels[1].errorbar(range(4), means, yerr=[low, high], fmt="D", color="#563b81", capsize=4)
panels[1].set_title("History vs fixed reservation rate 1", loc="left", fontsize=11, weight="bold")
fig.subplots_adjust(top=.85, bottom=.22, left=.075, right=.98, wspace=.36)
fig.text(.075, .035, "Each point averages 32 paired seeds. Whiskers show 95% bootstrap intervals. Panels use different vertical scales.",
         fontsize=8, color="#435867")
fig.savefig(root / "evidence/comparison.png", dpi=150)
