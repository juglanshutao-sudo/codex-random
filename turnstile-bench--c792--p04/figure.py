"""Render the paper figure. Only this optional script requires Matplotlib."""
import csv
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "evidence" / "v1"
with (DATA / "summary.csv").open() as f:
    rows = list(csv.DictReader(f))
with (DATA / "runs.csv").open() as f:
    gate = Counter(int(r["chips"]) for r in csv.DictReader(f)
                   if (r["graph"], r["unit"], r["budget"], r["method"]) == ("gate", "moves", "16", "random"))
fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
colors = {"clustered": "#943f2c", "alternating": "#127467"}
for name, color in colors.items():
    data = [r for r in rows if (r["graph"], r["method"], r["unit"]) == (name, "rotor-offset", "chips")]
    budgets = [int(r["budget"]) for r in data]
    left.scatter(budgets, [float(r["rmse"]) for r in data], marker="o" if name == "clustered" else "x",
                 label=name.capitalize(), color=color, zorder=3)
continuous = range(1, 510)
left.plot(continuous, [.5 / n**.5 for n in continuous], "--", color="#383c4c", label="IID theory")
left.set_xscale("log")
left.set_xticks([1, 8, 31, 64, 127, 509], ["1", "8", "31", "64", "127", "509"])
left.set(xlabel="Completed particles (log scale)", ylabel="RMSE of right-sink frequency",
         title="A    Same absorption probability, different order")
left.legend(frameon=False)
left.text(.98, .96, "64 initial offsets", transform=left.transAxes, ha="right", va="top", fontsize=9)
x = list(range(max(gate)+1))
right.bar(x, [100*gate[k]/256 for k in x], color=["#943f2c" if k == 0 else "#657d97" for k in x])
right.set(xlabel="Particles completed in 16 edge moves", ylabel="Share of random walks (%)",
          title="B    A holding gate can exhaust the budget")
right.set_xticks(x)
right.annotate(f"{gate[0]}/256\nundefined", (0, 100*gate[0]/256), (1.5, 43),
               arrowprops={"arrowstyle": "->", "lw": 1}, fontsize=9, ha="center")
right.set_ylim(0, 50)
for axis in (left, right):
    axis.spines[["right", "top"]].set_visible(False)
    axis.grid(axis="y", alpha=.2)
    axis.set_axisbelow(True)
    axis.title.set_fontsize(11)
fig.savefig(ROOT / "evidence" / "finite-budgets.png", dpi=160)
print(matplotlib.__version__)
