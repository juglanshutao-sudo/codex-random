"""Render the 252 exploratory strata saved by tracking.py study."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

from tracking import HOLD_TIMES, TRACKING_TIMES


def main():
    evidence = Path(__file__).resolve().parent / "evidence" / "sensitivity"
    with (evidence / "strata.csv").open(newline="") as file:
        data = {(int(r["delay_s"]), r["sensor"], int(r["hold_s"]), float(r["tracking_time_s"])):
                100 * float(r["median_reduction_vs_plain"]) for r in csv.DictReader(file)}

    fig, axes = plt.subplots(2, 2, figsize=(12.7, 8.7), layout="constrained")
    fig.suptitle("Recovery error reduction versus plain PI (%)", fontsize=18, weight="bold")
    norm = TwoSlopeNorm(vmin=-200, vcenter=0, vmax=100)
    for col, delay in enumerate((0, 16)):
        for row, sensor in enumerate(("clean", "noisy")):
            ax = axes[row, col]
            values = [[data[delay, sensor, hold, tt] for tt in TRACKING_TIMES] for hold in HOLD_TIMES]
            mesh = ax.imshow(values, cmap="BrBG", norm=norm, aspect="auto")
            for y, scores in enumerate(values):
                for x, score in enumerate(scores):
                    rgb = mesh.cmap(norm(score))[:3]
                    lum = sum(a * b for a, b in zip(rgb, (.2126, .7152, .0722)))
                    label = "0" if abs(score) < .5 else f"{score:.0f}"
                    ax.text(x, y, label, fontsize=9, ha="center", va="center",
                            color="white" if lum < .51 else "#161616")
            ticks = ["114.3" if 110 < t < 120 else f"{t:g}" for t in TRACKING_TIMES]
            ax.set_xticks(range(len(ticks)), ticks, rotation=32, ha="right")
            ax.set_yticks(range(len(HOLD_TIMES)), HOLD_TIMES)
            n = 4 if sensor == "clean" else 12
            ax.set_title(f"{delay} s delay · {sensor} sensor · median of {n}", loc="left", fontsize=12)
            if row == 1:
                ax.set_xlabel("Tracking time constant (s)")
            if col == 0:
                ax.set_ylabel("Unreachable hold (s)")
    fig.colorbar(mesh, ax=axes, location="bottom", shrink=.65, aspect=50, pad=.025,
                 label="Negative values indicate higher integrated temperature error")
    fig.savefig(evidence / "map.png", dpi=140)


if __name__ == "__main__":
    main()
