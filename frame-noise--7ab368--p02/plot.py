"""Render the registered sweep as a standalone figure (optional matplotlib)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
rows = json.loads((root / "evidence/main.json").read_text())["cases"]
selected = [r for r in rows if r["window"] == "hann" and r["floor"] == .01]
fig, (left, right) = plt.subplots(ncols=2, figsize=(9.2, 3.5), layout="constrained")
for r, color in zip(selected, ["#708590", "#377389", "#cf8b23", "#ac3b39"]):
    left.plot(range(r["hop"]), r["phase_energy"], label=f"H = {r['hop']}", color=color)
left.set(yscale="log", xlabel="Sample phase (n mod H)", ylabel="Overlap energy d",
         title="Coverage of the lifted Hann window")
left.legend(ncols=2, frameon=False)
hops = [r["hop"] for r in selected]
for field, label, marker, color in [
        ("worst_predicted", "Worst direction", "o", "#ac3b39"),
        ("white_predicted_rms", "White RMS", "s", "#377389")]:
    right.plot(hops, [r[field] for r in selected], label=label, marker=marker, color=color)
right.set(yscale="log", xticks=hops, xlabel="Hop H (samples)", ylabel="Output / coefficient L2 norm",
          title="Equal total perturbation energy")
right.legend(frameon=False)
for ax in (left, right):
    ax.grid(axis="y", alpha=.22)
    ax.spines[["top", "right"]].set_visible(False)
fig.savefig(root / "evidence/coverage.png", dpi=165)
