"""Render bundled research figure from exact output; requires Matplotlib."""
import json
from fractions import Fraction
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent
data = json.loads((here / "results/distributions.json").read_text())
fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
colors = {"ideal": "#222222", "uniform": "#27648a", "alternating": "#868478", "adaptive": "#b44c1c"}
markers = {"ideal": ".", "uniform": "o", "alternating": "s", "adaptive": "D"}
names = list(data["records"])
for i, p in enumerate(("uniform", "alternating", "adaptive")):
    values = [float(Fraction(data["records"][k][p]["max_error"])) for k in names]
    left.scatter(values, [x + (i - 1) * .16 for x in range(len(names))],
                 color=colors[p], marker=markers[p], label=p, s=33)
left.set_yticks(range(len(names)), [k.capitalize() for k in names])
left.invert_yaxis()
left.set_xlim(-0.02, .67)
left.set_xlabel("Maximum absolute first-passage CDF error")
left.set_title("Six prescribed pulse sequences", loc="left")
left.grid(axis="x", alpha=.2)
left.legend(loc="upper center", bbox_to_anchor=(.5, -.17), ncol=3, frameon=False, fontsize=9)
worst = data["worst_adaptive_trace"]
for p in colors:
    cdf = [float(Fraction(v)) for v in data["records"][worst][p]["cdf"]]
    right.step(range(9), cdf, where="post", color=colors[p], marker=markers[p],
               ms=3.5, label=p)
right.set_xlabel("Clock")
right.set_ylabel("Probability of first crossing by clock")
right.set_xticks(range(9))
right.set_ylim(-.03, 1)
right.set_title(f"First passage on the {worst} input", loc="left")
right.grid(alpha=.2)
right.legend(loc="upper left", frameon=False, ncol=2, fontsize=9)
for a in (left, right):
    a.spines[["top", "right"]].set_visible(False)
fig.savefig(here / "results/first-passage.png", dpi=150)
