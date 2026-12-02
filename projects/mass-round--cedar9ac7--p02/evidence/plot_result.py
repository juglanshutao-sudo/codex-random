"""Regenerate the optional research figure from the stored exact distributions."""
from fractions import Fraction
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent
study = json.loads((here / "permutations.json").read_text())
fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.0), layout="constrained")
colors = ("#126d75", "#b35b31")
ax = axes[0]
for i, (leaf, label) in enumerate([("alternating", "Alternating"), ("blocked", "Contiguous")]):
    p = json.loads((here / (leaf + ".json")).read_text())["systematic"]["group_distribution"]
    values = [float(Fraction(p.get(str(k), "0"))) for k in range(5)]
    ax.bar([x+(i-.5)*.34 for x in range(5)], values, width=.34,
           color=colors[i], label=label)
ax.set(xticks=range(5), yticks=[0,.25,.5,.75,1], xlabel="Units received by group A",
       ylabel="Probability", title="Eight equal quotas")
ax.legend(frameon=False, loc="upper right", fontsize=9)

ax = axes[1]
pairs = sorted((Fraction(k), int(v)) for k,v in study["variance_order_counts"].items())
ax.bar(range(len(pairs)), [v for _,v in pairs], color=colors[0], width=.68)
for i, (_,n) in enumerate(pairs):
    ax.text(i,n+6,str(n),ha="center",size=9)
ax.set(xticks=range(len(pairs)), xticklabels=[str(f) for f,_ in pairs],
       ylim=(0,405), xlabel="Variance of the fixed group's total",
       ylabel="Number of input orders", title="Six unequal quotas · all 720 orders")
for ax in axes:
    ax.spines[["right","top"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dededb", linewidth=.65)
    ax.tick_params(axis="x", labelsize=8)
fig.savefig(here / "order-effects.png", dpi=150)
