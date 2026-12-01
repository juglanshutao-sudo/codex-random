"""Optional: rebuild the static research figure (Matplotlib 3.10)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from model import parse_trace, encode

ROOT = Path(__file__).resolve().parent
evidence = ROOT / "evidence"
summary = json.loads((evidence / "summary.json").read_text())
cases = json.loads((evidence / "counterexamples.json").read_text())
fig = plt.figure(figsize=(11, 6.4), layout="constrained", facecolor="#fcfcfa")
gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.05])
ax = fig.add_subplot(gs[0, :])
names = ["complete", "single", "double"]
for y, name in enumerate(names):
    item = summary["writer_bootstrap"][name]
    point = item["mean_pp"]
    low, high = item["interval_pp"]
    colour = "#216652" if point > 0 else "#944e36"
    ax.hlines(y, low, high, color=colour, linewidth=3)
    ax.plot(point, y, "o", color=colour, markersize=9)
    ax.text(high + .11, y, f"{point:+.2f} pp", va="center", color=colour, fontweight="bold")
ax.axvline(0, color="#484942", linewidth=1)
ax.set(xlim=(-2.1, 3.55), ylim=(2.5,-0.5), yticks=range(3),
       yticklabels=["Intact", "One missing point", "Two adjacent points"], xlabel="Augmented minus clean accuracy (percentage points)")
ax.set_title("Accuracy change across 14 held-out writers", loc="left", weight="bold", fontsize=15)
ax.grid(axis="x", alpha=.13)
ax.spines[["top","left","right"]].set_visible(False)
for j,(case,title) in enumerate(zip(cases,["Augmentation harms", "Augmentation repairs", "High-margin shared error"])):
    ax = fig.add_subplot(gs[1, j])
    obs = parse_trace(case["observed"])
    actual = np.array(case["original"])
    filled = encode(np.array([obs]))[0,:16].reshape(8,2)
    ax.plot(*actual.T, "-", color="#b5b6af", linewidth=3, zorder=1)
    ax.plot(*obs.T, ".-", color="#2a4846", linewidth=2, markersize=7)
    idx = np.flatnonzero(np.isnan(obs[:,0]))
    sl = slice(idx[0]-1,idx[-1]+2)
    ax.plot(*filled[sl].T, "--", color="#a34a32", linewidth=2)
    ax.scatter(*actual[idx].T, s=36, facecolor="white", edgecolor="#555", zorder=3)
    ax.set(aspect="equal", xlim=(-8,108), ylim=(-8,108), xticks=[], yticks=[])
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.set_xlabel(f"UCI row {case['uci_test_row']}   ·   true {case['truth']}\nClean {case['clean_pred']}   /   augmented {case['aug_pred']}", fontsize=10)
    for spine in ax.spines.values():
        spine.set_color("#d3d6cf")
fig.savefig(evidence / "results.png", dpi=150, facecolor=fig.get_facecolor())
