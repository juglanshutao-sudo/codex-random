"""Generate the two-dimensional sweep figure from data/grid.csv (matplotlib)."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

with Path(sys.argv[1]).open() as file:
    rows = [r for r in csv.DictReader(file) if r["k"] == "2" and r["split"] == "False"]
fig, (left, right) = plt.subplots(1, 2, figsize=(9, 4.3), layout="constrained", width_ratios=[1.4, 1])
for w, color in zip([0., .25, .5, .75, 1.], ["#4b5563", "#008070", "#497cc6", "#be7244", "#ad3953"]):
    group = [r for r in rows if float(r["ring_weight"]) == w]
    x = [float(r["negative_mass"]) for r in group]
    y = [float(r["lingoes_raw"]) - float(r["positive_raw"]) for r in group]
    left.scatter(x, y, color=color, s=18, alpha=.76, label=f"{w:g}")
left.axhline(0, color="#343a40", lw=.8)
left.set(title="Distance error against the original matrix", xlabel="Negative inertia / absolute inertia",
         ylabel="Lingoes stress − positive-axis stress")
left.legend(title="Ring weight", fontsize=8, frameon=False)
gain = np.array([int(r["lingoes_preserved"]) - int(r["positive_preserved"]) for r in rows])
values, counts = np.unique(gain, return_counts=True)
bars = right.bar(values, counts, width=.58, color=["#ad3953" if v<0 else "#008070" if v>0 else "#75818c" for v in values])
right.bar_label(bars, padding=3)
right.set(title="Nearest-neighbor sets", xlabel="Change in number of preserved sets", ylabel="Matrix count",
          xticks=values, ylim=(0, max(counts)*1.14))
for axis in (left, right):
    axis.spines[["top", "right"]].set_visible(False)
fig.savefig(sys.argv[2], dpi=150)
