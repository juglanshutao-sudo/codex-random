"""Redraw the published figure from CSV, optionally using Matplotlib."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
with (HERE / "evidence/traces.csv").open() as f:
    trace = [row for row in csv.DictReader(f) if row["tag"] == "medium" and row["method"] == "sor"]
with (HERE / "evidence/runs.csv").open() as f:
    runs = list(csv.DictReader(f))

fig, (left, right) = plt.subplots(1, 2, figsize=(10.5, 4.3), constrained_layout=True)
steps = [int(r["sweeps"]) for r in trace]
for key, color, label in (("residual", "#30698e", "Relative residual"),
                          ("algebraic", "#a14923", "Algebraic error"),
                          ("actual", "#24735d", "Error vs continuous solution")):
    left.semilogy(steps, [float(r[key]) for r in trace], color=color, marker=".", label=label)
left.set(xlabel="Sweeps", ylabel="Infinity norm (residual normalized)", title="24 × 16 intervals  /  mixed modes, SOR")
left.legend(frameon=False, fontsize=8)
tags = ["coarse", "medium", "fine", "counterexample"]
indices = list(range(len(tags)))
for method, color, shift in (("jacobi", "#30698e", -.18), ("sor", "#a14923", .18)):
    counts = [int(next(r["sweeps"] for r in runs if r["tag"] == t and r["method"] == method)) for t in tags]
    bars = right.bar([i+shift for i in indices], counts, width=.36, color=color, label=method.upper())
    right.bar_label(bars, fontsize=8, padding=2)
right.set_yscale("log")
right.set_ylim(.55, 17000)
right.set_xticks(indices, ["12 × 8", "24 × 16", "48 × 32", "24 × 16\nmidband"])
right.set(ylabel="Sweeps to relative residual ≤ 1e−10", title="Equal stopping rule  /  different spatial modes")
right.legend(frameon=False, fontsize=8)
for ax in (left, right):
    ax.grid(axis="y", alpha=.18)
    ax.spines[["right", "top"]].set_visible(False)
fig.savefig(HERE / "evidence/convergence.png", dpi=150)
