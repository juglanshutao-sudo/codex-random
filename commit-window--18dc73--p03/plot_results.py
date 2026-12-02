"""Render the checked-in comparison (optional dependency: matplotlib)."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
with (ROOT / "results/matrix.csv").open() as stream:
    cells = {(r["trace"], r["policy"]): r for r in csv.DictReader(stream) if r["setup_us"] == "80"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": "#18322f",
                     "axes.labelcolor": "#18322f", "xtick.color": "#415751", "ytick.color": "#18322f"})
fig, axes = plt.subplots(2, 2, figsize=(9,4.85), constrained_layout=False)
fig.subplots_adjust(left=.20, right=.94, top=.72, bottom=.15, hspace=.70, wspace=.27)
fig.patch.set_facecolor("#faf9f5")
for i, (trace, label) in enumerate((("smooth","Smooth"), ("burst8","Bursts of eight"))):
    for j, (metric, title, limit) in enumerate((("p99_us","p99 confirmation (µs)",360),
                                              ("flushes","Flushes per 256 requests",130))):
        ax = axes[i,j]
        ax.set_facecolor("#faf9f5")
        values = [int(cells[trace,p][metric]) for p in ("eager","deadline-40")]
        ax.barh([1,0], values, height=.48, color=["#7b8881","#00766d"])
        ax.set(xlim=(0,limit), ylim=(-.56,1.56))
        ax.set_yticks([1,0], ["Eager","40 µs window"] if j == 0 else ["",""])
        ax.spines[["top","left","right"]].set_visible(False)
        ax.spines["bottom"].set_color("#c9ccc4")
        ax.tick_params(axis="y", length=0)
        for y,v in zip([1,0], values):
            ax.text(v+limit*.025, y, str(v), va="center", fontsize=11, fontweight="bold")
        if i == 0: ax.set_title(title, loc="left", pad=32, fontsize=12)
        if j == 0: ax.text(0,1.025,label,transform=ax.transAxes,fontsize=10,color="#53675e")
fig.text(.05,.935,"One arrival rate, two different outcomes",fontsize=20,fontweight="bold")
fig.text(.05,.865,"20,000 requests/s offered  •  80 µs per flush + 12 µs per record  •  FIFO capacity 8",
         fontsize=11,color="#53675e")
fig.text(.05,.035,"Simulated serial device. Equal request counts and observation windows. Data: results/matrix.csv.",
         fontsize=9,color="#53675e")
fig.savefig(ROOT / "comparison.png",dpi=155,metadata={"Software":"Commit Window"})
