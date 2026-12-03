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
