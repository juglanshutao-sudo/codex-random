"""Optional plot renderer. Usage: python3 figure.py evidence/startup.csv evidence/startup.png"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render(source, out):
    with source.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["law"] == "capped_power"]
    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(8.4, 4.0), layout="constrained")
    for ax, initial in zip(axes, ("stationary", "ordinary")):
        ax.set_title("Already in equilibrium" if initial == "stationary" else "Opening at a renewal", loc="left")
        for measure, label, color, offset in (("full_wait", "Full wait", "#174B78", -0.06),
                                               ("recorded_wait", "Recorded wait", "#AB4628", 0.06)):
            selected = sorted((r for r in rows if r["initial"] == initial and r["measure"] == measure),
                              key=lambda r: int(r["window"]))
            xs = [i + offset for i in range(len(selected))]
            ax.plot(xs, [float(r["exact_mean"]) for r in selected], color=color, label=label)
            ax.errorbar(xs, [float(r["sample_mean"]) for r in selected],
                        yerr=[2 * float(r["analytic_se"]) for r in selected], color=color,
                        fmt="o", markersize=4, capsize=3, linestyle="none")
        ax.set_xticks([0, 1, 2], [16, 64, 256])
        ax.set_xlim(-0.25, 2.25)
        ax.set_ylim(0, 10)
        ax.grid(axis="y", alpha=0.25)
        ax.spines[["right", "top"]].set_visible(False)
        ax.set_xlabel("Observation window (ticks)")
    axes[0].set_ylabel("Mean passenger wait (ticks)")
    axes[0].legend(loc="lower right", frameon=False)
    fig.suptitle("Rare long gaps affect both the start and the end of a survey", fontsize=13)
    fig.savefig(out, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    render(args.source, args.out)
