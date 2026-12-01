"""Optional figure generation from the two saved CSV files; requires matplotlib."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

evidence = Path(__file__).resolve().parents[1] / "evidence"
with (evidence / "grid.csv").open() as stream:
    grid = list(csv.DictReader(stream))
with (evidence / "spectrum-example.csv").open() as stream:
    spectrum = list(csv.DictReader(stream))

fig, axes = plt.subplots(1, 2, figsize=(10, 4.1), constrained_layout=True)
fig.patch.set_facecolor("#fbfaf6")
for ax in axes:
    ax.set_facecolor("#fbfaf6")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#dededc", linewidth=0.7)
    ax.set_ylim(0, 38)
    ax.set_ylabel("Reflected incident power (%)")
reference = 100 * float(next(r for r in grid if r["index_case"] == "high")["R_incoherent"])
for ax in axes:
    ax.axhline(reference, linestyle="--", linewidth=1.3, color="#535864", label="Incoherent sum")
axes[0].plot([550 * float(r["wavenumber_per_nm"]) for r in spectrum],
             [100 * float(r["R"]) for r in spectrum], ".-", color="#186c73", label="Spectral samples")
axes[0].set(xlabel="Vacuum wavenumber / central wavenumber", title="One full fringe across the band")
for multiple, color, marker in [(8, "#186c73", "o"), (256, "#ad5532", "s")]:
    rows = [r for r in grid if r["index_case"] == "high"
            and int(r["samples_requested"]) == 1024 and int(r["quarter_wave_multiple"]) == multiple]
    axes[1].plot([100 * float(r["bandwidth"]) for r in rows], [100 * float(r["R"]) for r in rows],
                 marker=marker, color=color, label=f"Thickness {multiple} × quarter wave")
axes[1].set(xlabel="Full wavenumber bandwidth (%)", title="Band-integrated reflectance")
for ax in axes:
    ax.legend(frameon=False, loc="upper center", fontsize=8)
fig.savefig(evidence / "fringes.png", dpi=155)
