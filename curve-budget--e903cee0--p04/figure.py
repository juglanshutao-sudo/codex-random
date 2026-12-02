"""Render the two saved witnesses. Optional dependency: matplotlib."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    plt.rcParams.update({"font.size": 8, "svg.fonttype": "none", "svg.hashsalt": "curve-budget"})
    fig, axes = plt.subplots(2, 3, figsize=(9, 4.5), sharex=True, sharey=True,
                             constrained_layout=True)
    colors = ["#7954a3", "#bd4b26", "#245b94"]
    for row, (case, label) in enumerate([("pulse-reversal", "Four single-sample pulses"),
                                         ("sine-reversal", "Two sine cycles")]):
        path = Path("results/examples")
        selected = json.loads((path / (case + ".json")).read_text())
        with (path / (case + ".csv")).open() as f:
            points = [(float(r["x"]),float(r["y"])) for r in csv.DictReader(f)]
        for col, scores in enumerate(selected["scores"]):
            ax = axes[row, col]
            method = scores["method"]
            ax.plot(*zip(*points), color="#7d838b", lw=1.4, label="Full trace")
            knots = [points[i] for i in selected["indices"][method]]
            ax.plot(*zip(*knots), color=colors[col], lw=1.1, marker="o", markersize=3.3,
                    label=f"{selected['budget']} vertices")
            ax.set_title(f"{method.upper()}    RMSE {scores['rmse']:.3f}    Pixel loss {scores['pixel_loss']:.3f}",
                         loc="left", fontsize=8)
            if not col:
                ax.set_ylabel(label + "\nAmplitude")
            if row:
                ax.set_xlabel("Sample index")
            ax.spines[["top", "right"]].set_visible(False)
            ax.set_xticks([0,64,128,192,256])
            ax.set_yticks([-1,0,1])
            ax.legend(loc="lower left", frameon=True, fontsize=7)
    fig.savefig("results/witnesses.svg", metadata={"Date": None})
    plt.close(fig)


if __name__ == "__main__":
    main()
