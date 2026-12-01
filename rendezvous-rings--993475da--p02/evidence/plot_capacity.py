"""Regenerate the optional research figure from the archived capacity endpoints."""
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parent
with (ROOT / "study" / "observations.csv").open() as inp:
    sample = [row for row in csv.DictReader(inp) if row["case"] == "standard" and row["event"] == "base"
              and (row["method"] == "hrw" or row["vnodes"] == "128")]

fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.2), layout="constrained")
colors = {"hrw": "#167267", "ring": "#b65c25"}
left, right = axes
seeds = sorted({int(row["seed"]) for row in sample})
for method in colors:
    by_seed = {int(r["seed"]): float(Fraction(r["hot_share_max"])) for r in sample if r["method"] == method}
    offset = -.055 if method == "hrw" else .055
    left.scatter([i + offset for i in range(len(seeds))], [by_seed[s] for s in seeds], s=38, color=colors[method],
                 marker="o" if method == "hrw" else "s", label="HRW" if method == "hrw" else "Ring × 128", zorder=3)
for i, seed in enumerate(seeds):
    pair = {r["method"]: float(Fraction(r["hot_share_max"])) for r in sample if int(r["seed"]) == seed}
    left.plot([i-.055, i+.055], [pair["hrw"], pair["ring"]], color="#a6b2b2", linewidth=1, zorder=1)
left.set_xticks(range(len(seeds)), seeds)
left.set_ylim(.020, .043)
left.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
left.set(xlabel="Hash seed", ylabel="Maximum feasible hot-object share", title="16 nodes · 4,096 keys · capacity 1.5× mean")
left.legend(frameon=False, ncol=2, loc="lower left")

# The interior example's node counts [0, 1, 3] are pinned by an end-to-end test.
p = [i / 400 for i in range(100, 401)]
right.axvspan(5/12, 7/12, color="#bce0c9", alpha=.6, label="Feasible shares")
right.plot(p, [3*x for x in p], color="#253b64", label="Hot owner")
right.plot(p, [3*(1-x) for x in p], color="#87557a", label="Other busy node")
right.axhline(7/4, color="#444", linestyle="--", linewidth=1, label="Capacity")
right.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
right.set(xlim=(.25, 1), ylim=(0, 3.05), xlabel="Hot-object request share", ylabel="Node demand / mean",
          title="3 nodes · 4 keys · capacity 1.75× mean")
right.legend(frameon=False, fontsize=8, ncol=2, loc="upper left")
for ax in axes:
    ax.grid(axis="y", color="#e3e7e7", linewidth=.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
fig.savefig(ROOT / "capacity.png", dpi=160)
