"""Render the two published panels from raw CSV files (Matplotlib optional)."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent / "evidence"


def read(name):
    with (ROOT/name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def main():
    rows = [r for r in read("sweep.csv") if float(r["gap_rad"]) == 1e-14]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.8, 4.25), layout="constrained")
    colors = {"angle": "#ad522e", "gap": "#126976", "gap_matched": "#57528e"}
    for chart, label in [("angle", "Angle"), ("gap", "Gap"), ("gap_matched", "Matched gap")]:
        for event in ("endpoint", "hermite"):
            sel = [r for r in rows if r["chart"] == chart and r["event"] == event]
            x = [int(1/float(r["step"])) for r in sel]
            y = [float(r["rel_error"]) for r in sel]
            solid = event == "hermite"
            ax.plot(x, y, color=colors[chart], linestyle="-" if solid else ":",
                    marker="o" if solid else "x", markersize=4, label=f"{label} / {event}")
    ax.set_yscale("log")
    ax.set_ylabel("Absolute relative period error")
    ax.set_title("Period error at a release gap of 10⁻¹⁴ rad", loc="left", fontsize=11)
    ax.legend(fontsize=8, ncol=2, frameon=False, loc="lower left")
    for gap, color in [(1e-12, "#759455"), (1e-14, "#ad522e"), (1e-16, "#254e76")]:
        sel = [r for r in read("stall.csv") if float(r["gap_rad"]) == gap]
        observed = [r for r in sel if r["measured_first"]]
        bx.plot([1/float(r["step"]) for r in sel], [int(r["predicted_first"]) for r in sel],
                color=color, linewidth=1.2, label=f"{gap:.0e} rad")
        bx.scatter([1/float(r["step"]) for r in observed], [int(r["measured_first"]) for r in observed],
                   color=color, s=25)
    extra = [r for r in read("extended.csv") if 1/float(r["step"]) >= 128]
    bx.scatter([1/float(r["step"]) for r in extra], [int(r["first_motion_step"]) for r in extra],
               color="#254e76", marker="x", s=48, label="Extended horizon")
    bx.set_yscale("log")
    bx.set_ylabel("Index of first position update")
    bx.set_title("Predicted onset (lines) and measured onset (points)", loc="left", fontsize=11)
    bx.legend(frameon=False, fontsize=8)
    for plot in (ax, bx):
        plot.grid(True, axis="y", alpha=.22)
        plot.spines[["top","right"]].set_visible(False)
        plot.set_xscale("log", base=2)
        ticks = [8, 16, 32, 64, 128, 256]
        plot.set_xticks(ticks, labels=[str(x) for x in ticks])
        plot.set_xlabel("Steps per unit time (1/h)")
    fig.savefig(ROOT/"period-and-stall.png", dpi=165)


if __name__ == "__main__":
    main()
