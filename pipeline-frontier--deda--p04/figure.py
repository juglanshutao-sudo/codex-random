"""Optional publication figure from CSV evidence. Requires matplotlib."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parent / "evidence"
COLORS = {"mean": "#31588e", "seasonal": "#b04c25", "corrected": "#38725e"}
NAMES = {"mean": "Rolling mean", "seasonal": "Seasonal naive", "corrected": "Residual corrected"}


def read(name):
    with (ROOT / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def make():
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.3), layout="constrained")
    ax, bx = axes
    table = read("frontier.csv")
    for name, color in COLORS.items():
        vals = [r for r in table if (r["scenario"], r["store_lead"], r["source_lead"], r["policy"])
                == ("season", "2", "3", name)]
        ax.plot([float(r["cost"]) for r in vals], [float(r["fill"]) for r in vals],
                marker="o", color=color, label=NAMES[name], linewidth=1.8)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set(title="Stable season · 24 paired seeds", xlabel="Mean holding + backlog cost per period",
           ylabel="Immediate unit fill rate")
    ax.legend(frameon=False)
    for name in ("mean", "seasonal"):
        rows = read("flip-" + name + ".csv")[66:96]
        bx.step([int(r["t"]) for r in rows], [int(r["backlog"]) for r in rows], where="mid",
                color=COLORS[name], label=NAMES[name], linewidth=2)
    bx.axvspan(71.5, 83.5, color="#d8c794", alpha=.35, label="First shifted cycle")
    bx.set(title="Phase flip · seed 0, buffer 4", xlabel="Period", ylabel="Customer backlog at close (units)")
    bx.legend(frameon=False)
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", alpha=.2)
    fig.savefig(ROOT / "study.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    make()
