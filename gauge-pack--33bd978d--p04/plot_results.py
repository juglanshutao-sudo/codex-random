"""Render the mixed-regime, high-amplitude panel from recorded condition summaries."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
rows = list(csv.DictReader((HERE / "evidence/results/conditions.csv").open()))
panels = [("pct_saved", "One selector byte per block"),
          ("packed_pct_saved", "Eight selectors per byte")]
fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.5), sharey=True, layout="constrained")
dwells = (8, 32, 128, 512)
blocks = (8, 32, 128)
for ax, (name, title) in zip(axes, panels):
    lookup = {(int(r["dwell"]), int(r["block"])): float(r[name]) for r in rows
              if r["trace"] == "mixed" and r["amplitude"] == "high"}
    data = np.array([[lookup[d, b] for b in blocks] for d in dwells])
    ax.imshow(data, cmap="BrBG", vmin=-18, vmax=18, aspect="auto")
    for i, d in enumerate(dwells):
        for j, b in enumerate(blocks):
            val = data[i, j]
            ax.text(j, i, f"{val:+.1f}%", ha="center", va="center",
                    color="white" if abs(val) > 10.5 else "#202525", fontsize=10)
    ax.set_title(title, fontsize=11)
    ax.set_xlabel("Block size (samples)")
    ax.set_xticks(range(3), blocks)
    ax.set_yticks(range(4), dwells)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
axes[0].set_ylabel("Target regime dwell (samples)")
fig.suptitle("Complete frame savings against the best fixed stream per trace", fontsize=13)
fig.savefig(HERE / "evidence/selector-costs.png", dpi=155, facecolor="white")
