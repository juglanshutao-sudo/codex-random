"""Draw the annual curves and their residuals from the archived daily evidence."""
import csv
from datetime import date
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt, dates as mdates

path = Path(__file__).resolve().parent / "evidence"
with (path / "holdout.csv").open() as stream:
    rows = list(csv.DictReader(stream))
days = [date.fromisoformat(r["date"]) for r in rows]
fig, axes = plt.subplots(2, 1, sharex=True, figsize=(9, 5.5), layout="constrained")
ink = "#214557"
teal = "#0a765c"
red = "#ad4f24"
axes[0].plot(days, [float(r["jpl_s"])/60 for r in rows], color=ink, lw=2, label="JPL DE441")
axes[0].axhline(0, color="#acb4b7", lw=0.8)
axes[0].set_ylabel("Apparent − mean (min)")
axes[0].legend(frameon=False, loc="upper left")
for which, label, color in [("harmonic", "Calendar harmonic", red), ("orbital", "Kepler model", teal)]:
    axes[1].plot(days, [float(r[which+"_minus_jpl_s"]) for r in rows], label=label, color=color, lw=1.8)
for limit in (-30, 30):
    axes[1].axhline(limit, ls=":", color="#80898d", lw=1)
axes[1].set_ylabel("Model − JPL (s)")
axes[1].set_xlabel("2023 · Daily at 12 UTC, 0° longitude and latitude")
axes[1].legend(ncol=2, frameon=False, loc="lower center")
axes[1].set_ylim(-52,52)
axes[1].xaxis.set_major_locator(mdates.MonthLocator())
axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
axes[1].set_xlim(days[0],days[-1])
for ax in axes:
    ax.spines[["right","top"]].set_visible(False)
    ax.grid(axis="y", alpha=.15)
fig.suptitle("Where the sundial approximation loses half a minute", fontsize=15)
fig.savefig(path / "annual-comparison.png", dpi=160)
