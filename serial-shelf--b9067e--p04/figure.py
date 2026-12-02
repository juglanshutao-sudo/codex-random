"""Draw a printable risk comparison from the raw experiment (Matplotlib optional)."""
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

with Path("evidence/grid.csv").open() as src:
    records = {(r["layout"], int(r["gap"]), int(r["k"])): Fraction(r["count_mse_delta"])
               for r in csv.DictReader(src)}
fig, (matrix, lines) = plt.subplots(1, 2, figsize=(12.3, 5.25), width_ratios=[1.5, 1])
fig.subplots_adjust(top=.77, bottom=.18, left=.12, right=.97, wspace=.38)
fig.suptitle("Does the continuous-number correction improve the count estimate?",
             x=.045, y=.955, ha="left", fontsize=17, fontweight="bold", color="#162d37")
fig.text(.045, .866, "12 eligible copies  /  one block of unused numbers  /  exact sampling without replacement",
         color="#475a63", fontsize=10)
rows = [("tail", 0)] + [(loc, g) for g in (1, 3, 6) for loc in ("head", "middle", "tail")]
colors = ["#287a72", "#e2e4df", "#ca674a"]
cells = [[(d > 0) - (d < 0) for d in (records[loc, g, k] for k in range(1, 13))]
         for loc, g in rows]
matrix.imshow(cells, aspect="auto", cmap=ListedColormap(colors), vmin=-1, vmax=1)
matrix.set_yticks(range(len(rows)), ["Continuous"]+[f"{loc.title()} gap {g}" for loc, g in rows[1:]])
matrix.set_xticks(range(12), range(1, 13))
matrix.set_xlabel("Sample size")
matrix.set_title("Lower mean squared error", loc="left", fontsize=11, fontweight="bold")
for i in range(13):
    matrix.axvline(i-.5, color="white", lw=.7)
for i in range(11):
    matrix.axhline(i-.5, color="white", lw=.7)
for loc, marker, color in (("head", "o", "#ae512d"), ("middle", "s", "#535c86"), ("tail", "^", "#287a72")):
    gs = [0, 1, 3, 6]
    lines.plot(gs, [float(records[loc, g, 3]) for g in gs], marker=marker, label=loc.title(),
               color=color, lw=1.6, markerfacecolor="white", markersize=6)
lines.axhline(0, color="#58646a", lw=.8)
lines.grid(axis="y", alpha=.2)
lines.set_xticks([0, 1, 3, 6])
lines.set_xlabel("Number of unused slots")
lines.set_ylabel("MSE(corrected) − MSE(maximum), copies²")
lines.set_title("Size of the difference at k = 3", loc="left", fontsize=11, fontweight="bold")
lines.legend(frameon=False, loc="upper left")
for ax in (matrix, lines):
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(length=0, pad=4, labelsize=9)
for x, color, label in zip([.12, .24, .34], colors, ["Corrected", "Equal", "Maximum"]):
    fig.text(x, .045, "■", color=color, fontsize=15)
    fig.text(x+.02, .047, label, fontsize=9, color="#243c47")
fig.savefig("evidence/risk.png", dpi=145, facecolor="white")
