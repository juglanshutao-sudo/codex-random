"""Draw the primary and exploratory measurements from the published CSV files."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).parent / "evidence"
with (root / "summary.csv").open() as f:
    primary = [r for r in csv.DictReader(f) if r["case"] == "primary"]
with (root / "scale.csv").open() as f:
    scale = list(csv.DictReader(f))
fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
for method, label, color in [("bottom","Bottom-k","#00716f"),("minhash","MinHash","#8b3c60")]:
    rows = [r for r in primary if r["method"] == method]
    x = [int(r["k"]) for r in rows]
    left.plot(x, [float(r["ideal_rmse"]) for r in rows], color=color, linestyle=":")
    left.plot(x, [float(r["rmse"]) for r in rows], color=color, marker="o", label=label)
left.set(xlabel="Retained 64-bit slots per set", ylabel="RMSE", xticks=[16,64,128],
         title="Union of 96 IDs, 32 shared")
left.set_ylim(bottom=-.005)
left.legend(frameon=False)
for layout, label, color in [("sequential","Sequential IDs","#005f73"),("scattered","Scattered IDs","#bb5a10")]:
    rows = [r for r in scale if r["layout"] == layout]
    x = [int(r["n"])/64 for r in rows]
    right.plot(x, [float(r["ratio"]) for r in rows], color=color, marker="o", label=label)
right.plot(x, [float(r["ideal_ratio"]) for r in rows], linestyle=":", color="#333333", label="Ideal permutation")
right.axhline(1, color="#959595", linewidth=.75)
right.set(xlabel="Union size / 64 slots", ylabel="RMSE ratio (bottom-k / MinHash)",
          title="Fixed Jaccard ⅓, held-out seeds", xscale="log", xticks=x, xticklabels=["1.5","6","24"])
right.legend(frameon=False)
for ax in (left, right):
    ax.grid(axis="y", alpha=.2)
    ax.spines[["right","top"]].set_visible(False)
fig.savefig(root / "comparison.png", dpi=160)
