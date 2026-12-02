"""Optional figure regeneration with Matplotlib. Standard-library experiments are independent."""
import csv
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

with Path("evidence/cells.csv").open(newline="") as source:
    rows = [r for r in csv.DictReader(source) if r["layout"] == "original" and r["page_ids"] == "1024"]
colors = {"gap": "#216c86", "fill": "#ac4926", "raw": "#667567"}
names = {"gap": "Gap list", "fill": "Fill bitmap", "raw": "Raw bitmap"}
fig, (left, right) = plt.subplots(1, 2, figsize=(9.8, 3.65), layout="constrained")
for ax, key, codecs in ((left, "total_bytes", ("gap", "fill")), (right, "anchored_p95", ("gap", "fill", "raw"))):
    for codec in codecs:
        values = [[int(r[key]) for r in rows if r["codec"] == codec and int(r["cluster_eighths"]) == k]
                  for k in range(9)]
        ax.fill_between(range(9), [min(v) for v in values], [max(v) for v in values],
                        color=colors[codec], alpha=.12, linewidth=0)
        ax.plot(range(9), [median(v) for v in values], "o-", color=colors[codec], label=names[codec],
                markersize=4, linewidth=2)
    ax.set_xticks(range(0, 9, 2), ["0", "1/4", "1/2", "3/4", "1"])
    ax.set_xlabel("Fraction allocated to 32-ID clusters")
    ax.spines[["right", "top"]].set_visible(False)
    ax.grid(axis="y", alpha=.25)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, loc="upper right")
left.set_title("Storage", loc="left", fontweight="bold")
left.set_ylabel("Serialized bytes (including directory)")
right.set_title("Anchored 32-ID queries", loc="left", fontweight="bold")
right.set_ylabel("p95 logical payload bytes read")
fig.savefig("evidence/crossover.png", dpi=160)
