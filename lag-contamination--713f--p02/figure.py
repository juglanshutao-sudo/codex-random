"""Plot the exported means. Usage: python figure.py OUTPUT_DIRECTORY"""
import csv
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

path = Path(sys.argv[1])
with (path / "lags.csv").open(encoding="utf8") as stream:
    rows = list(csv.DictReader(stream))
fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.8), layout="constrained")
for ax, case, label in zip(axes, ["mid15", "edge15", "block15"],
                            ["Interior point", "End point", "Five-point block"]):
    sample = [row for row in rows if row["case"] == case]
    for field, name, color, style in [
        ("mean_m", "Matheron", "#a64022", "-"),
        ("mean_ch", "Cressie–Hawkins", "#12665a", "-"),
        ("truth", "Clean truth", "#303342", "--"),
    ]:
        ax.plot([int(r["lag"]) for r in sample], [float(r[field]) for r in sample],
                label=name, color=color, ls=style, lw=2)
    ax.spines[["right", "top"]].set_visible(False)
    ax.set(xlabel="Lag (grid steps)", title=label, xticks=[1, 4, 8, 12], ylim=(0, 6))
    ax.grid(axis="y", alpha=.2)
axes[0].set_ylabel("Mean estimated semivariance")
axes[0].legend(loc="upper left", frameon=False)
fig.suptitle("Spatial reach of a +15 offset", fontsize=16)
fig.savefig(path / "curves.png", dpi=160)

with (path / "target_summary.csv").open(encoding="utf8") as stream:
    targets = {(r["case"], r["target"]): r for r in csv.DictReader(stream)}
fig, axes = plt.subplots(1, 2, figsize=(8, 3.8), layout="constrained", sharey=True)
for ax, key, label in zip(axes, ["clean_field", "structure_included"],
                          ["Offset treated as error", "Offset treated as signal"]):
    for dx, field, color, method in [
        (-.19, "median_mae_m", "#a64022", "Matheron"),
        (.19, "median_mae_ch", "#12665a", "Cressie–Hawkins"),
    ]:
        values = [float(targets[(case, key)][field]) for case in ("mid15", "edge15", "block15")]
        ax.bar([i + dx for i in range(3)], values, width=.36, color=color, label=method)
    ax.set(xticks=[0, 1, 2], xticklabels=["Midpoint", "Edge", "Block"], title=label)
    ax.spines[["right", "top"]].set_visible(False)
    ax.grid(axis="y", alpha=.18)
    ax.set_axisbelow(True)
axes[0].set_ylabel("Median profile MAE")
axes[0].legend(frameon=False)
fig.suptitle("Scoring the same estimates against two targets", fontsize=14)
fig.savefig(path / "targets.png", dpi=160)
