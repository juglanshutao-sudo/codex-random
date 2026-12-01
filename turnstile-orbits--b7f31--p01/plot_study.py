"""Render figure from the released raw rows. Optional dependency: matplotlib."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
data = ROOT / "evidence" / "study"
with (data / "trace.csv").open() as handle:
    trace = [r for r in csv.DictReader(handle) if int(r["N"]) == 64]
paired = json.loads((data / "paired.json").read_text())
fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2), layout="constrained")
colors = {"cat": "#00695c", "shear": "#a64120", "identity": "#5b6472"}
for name in colors:
    rows = [r for r in trace if r["map"] == name]
    left.plot([int(r["t"]) for r in rows], [float(r["entropy_bit"]) for r in rows],
              lw=1.7, label=name, color=colors[name])
left.axhline(3.4, color="grey", linestyle=":", linewidth=1)
left.annotate("exact return", xy=(48, 0), xytext=(35, 1.0),
              arrowprops={"arrowstyle": "->", "color": "#384150"}, fontsize=9)
left.set(xlabel="Iteration", ylabel="Coarse entropy (bits)",
         title="The same 256 points on a 64 × 64 torus", ylim=(-0.15, 4.25))
left.legend(frameon=False, loc="center right")
right.scatter([p["N"] for p in paired], [p["cat_order"] for p in paired],
              marker="o", color=colors["cat"], s=35)
right.set(xlabel="Grid side N", ylabel="Global period (iterations)",
          title="Exact recurrence across the 15 grids")
for plot in (left, right):
    plot.spines[["top","right"]].set_visible(False)
    plot.grid(axis="y", color="#dededb", linewidth=0.7)
    plot.set_axisbelow(True)
fig.savefig(ROOT/"evidence"/"recurrence.png", dpi=150)
