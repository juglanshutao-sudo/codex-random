"""Optional. Render the frozen comparison from summary.csv."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

folder = Path(sys.argv[1])
with (folder / "summary.csv").open() as f:
    rows = list(csv.DictReader(f))
labels = ("Release now", "Fixed cap", "Point ETA", "Adjusted ETA", "Residual model", "Known arrival*")
colors = ("#337488", "#e7a652", "#926985")
fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.8), sharex=True, sharey=True)
for ax, label, title in zip(axes, ("calibrated", "late_shift"), ("Calibrated arrivals", "Feeder arrives 60 s later")):
    data = [r for r in rows if r["scenario"] == label]
    left = [0.] * len(data)
    for key, color in zip(("transfer", "ride", "downstream"), colors):
        values = [float(r[key]) for r in data]
        ax.barh(range(len(data)), values, left=left, color=color, height=.61)
        left = [a+b for a, b in zip(left, values)]
    ax.set_yticks(range(len(labels)), labels)
    ax.set_title(title, loc="left", fontsize=12)
    ax.set_xlabel("Passenger-minutes per connection")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", alpha=.16)
axes[0].invert_yaxis()
fig.legend([Patch(color=c) for c in colors], ["Transfer wait", "Onboard delay", "Downstream excess wait"],
           loc="lower center", bbox_to_anchor=(.50, .07), ncol=3, frameon=False)
fig.text(.04, .018, "*Known arrival is a diagnostic lower bound.  32 paired synthetic days per scenario.", fontsize=9)
fig.tight_layout(rect=(0, .17, 1, .99))
fig.savefig(sys.argv[2], dpi=160)
