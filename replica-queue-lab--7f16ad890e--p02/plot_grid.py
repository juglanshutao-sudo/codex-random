"""Optional figure renderer. The simulator and terminal demo have no dependencies."""
import csv
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent
mpl.rcParams.update({"svg.fonttype": "none", "font.family": "DejaVu Sans", "svg.hashsalt": "replica-queue-v1"})
rows = list(csv.DictReader((ROOT / "evidence/v1/grid.csv").open(encoding="utf-8")))
fig, ax = plt.subplots(figsize=(8.2, 4.5))
loads = sorted({float(row["rho"]) for row in rows})
corrs = sorted({float(row["corr"]) for row in rows})
for row in rows:
    x, y = corrs.index(float(row["corr"])), loads.index(float(row["rho"]))
    if row["delta_mean"]:
        delta = float(row["delta_mean"])
        fill = "#d8eee4" if delta < 0 else "#f8dfc4"
        label = f"{delta:+.2f}"
    else:
        fill, label = "#d9dde1", "critical" if float(row["race_load"]) == 1 else "overload"
    ax.add_patch(Rectangle((x - .5, y - .5), 1, 1, color=fill, ec="white", lw=2))
    ax.text(x, y, label, va="center", ha="center", fontsize=13, color="#18272e")
ax.set(xlim=(-.5, 3.5), ylim=(3.5, -.5), xticks=range(4), yticks=range(4),
       xticklabels=[f"{c:.2f}" for c in corrs], yticklabels=[f"{l:.2f}" for l in loads],
       ylabel="Baseline load", xlabel="Within-job service correlation")
ax.tick_params(length=0, pad=7)
for spine in ax.spines.values():
    spine.set_visible(False)
fig.subplots_adjust(left=.14, right=.97, top=.78, bottom=.23)
fig.text(.14, .92, "When do two copies finish sooner?", fontsize=19, weight="bold", color="#18272e")
fig.text(.14, .84, "Mean response difference  ·  two copies minus one  ·  12 paired seeds", fontsize=11)
fig.text(.14, .045, "Negative values favor racing. Gray cells have no stationary response mean.", fontsize=10)
fig.savefig(ROOT / "evidence/latency-grid.svg", metadata={"Date": None})
