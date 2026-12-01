"""Render the registered clean pole scan and three middle-input perturbation sizes."""
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

folder = Path(__file__).resolve().parent / "evidence"
with (folder / "cases.csv").open(encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream))

powers = (4, 12, 28, 44, 60)
index = {(r["family"], r["n"], Fraction(r["h"])): r for r in rows}
fig, (left, right) = plt.subplots(1, 2, figsize=(9.2, 3.6), constrained_layout=True)
for metric, label, color, marker in [
    ("fold_error", "Exact extrapolation", "#98461c", "o"),
    ("raw_error", "Third input", "#365879", "s"),
]:
    errors = [float(Fraction(index[(f"pole_{k}", "0", 0)][metric])) for k in powers]
    left.plot(powers, errors, label=label, marker=marker, color=color)
left.set_title("Error against the known limit", loc="left")
left.set_ylabel("Absolute error")
for exponent, color, marker in [(20, "#7c355f", "o"), (40, "#216c58", "s"), (56, "#925b22", "^")]:
    shifts = [Fraction(index[(f"pole_{k}", "0", Fraction(1, 2**exponent))]["measurement_shift"])
              for k in powers]
    right.plot(powers, [float(abs(x)) for x in shifts], color=color, marker=marker,
               label=f"$h=2^{{-{exponent}}}$")
right.set_title("Response to a perturbed middle input", loc="left")
right.set_ylabel("Absolute change in extrapolation")
for axis in (left, right):
    axis.set_yscale("log")
    axis.set_xticks(powers)
    axis.set_xlabel("k in B = −4/9 + 2⁻ᵏ")
    axis.grid(axis="y", alpha=0.22)
    axis.spines[["right", "top"]].set_visible(False)
    axis.legend(frameon=False, fontsize=8)
fig.savefig(folder / "pole-scan.png", dpi=160)
