"""Regenerate the published two-panel brace comparison (optional Matplotlib)."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from hinge import analyze

ROOT = Path(__file__).resolve().parent
fig, axes = plt.subplots(1, 2, figsize=(9, 3.7))
for ax, example, highlighted, color, title in zip(
    axes, ["leaf", "recovered-rank"], [["A", "E"], ["C", "D"]], ["#9d451e", "#146759"],
    ["Axial brace across a leaf", "Brace across a flat triangle"],
):
    model = json.loads((ROOT / "examples" / (example + ".json")).read_text())
    state = analyze(model)["original"]
    option = next(item for item in state["brace_options"] if item["edge"] == highlighted)
    vertices = model["vertices"]
    for a, b in model["bars"]:
        x, y = zip(vertices[a], vertices[b])
        ax.plot(x, y, color="#8b969b", lw=1.8, zorder=1)
    x, y = zip(*(vertices[n] for n in highlighted))
    ax.plot(x, y, color=color, lw=3.2, dashes=(4, 2.4), zorder=2)
    for name, (x, y) in vertices.items():
        ax.scatter(x, y, s=48, color="#18272d", zorder=3)
        ax.annotate(name, (x, y), (0, 8 if y else -15), textcoords="offset points",
                    ha="center", color="#18272d", weight="bold")
    ax.set(xlim=(-.5, max(x for x, y in vertices.values())+.5), ylim=(-.58, 2.55), aspect="equal")
    ax.axis("off")
    ax.set_title(title, color="#18272d", fontsize=13, weight="bold")
    gains = f"Generic +{option['generic_gain']}     Realized +{option['realized_gain']}"
    ax.text(.5, -.04, f"{'–'.join(highlighted)}    {gains}", transform=ax.transAxes, ha="center",
            color=color, weight="bold", fontsize=11)
fig.subplots_adjust(left=.045, right=.96, top=.86, bottom=.17, wspace=.16)
fig.savefig(ROOT / "evidence" / "brace-comparison.png", dpi=160, bbox_inches="tight", facecolor="white")
