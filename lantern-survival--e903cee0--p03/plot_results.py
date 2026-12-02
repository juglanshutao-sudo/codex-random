"""Optional rendering helper; read the generated summary and draw the RMST biases."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root / "evidence/summary.csv").open() as handle:
    rows = list(csv.DictReader(handle))
colors = ("#067D72", "#913747", "#395A9A")
fig, panels = plt.subplots(1, 3, figsize=(9.3, 3.5), sharey=True)
for panel, regime, title in zip(panels, ("independent", "fragile_early", "durable_early"),
                                ("Independent", "Fragile devices leave early", "Durable devices leave early")):
    for color, method, label in zip(colors, ("km", "complete_case", "censor_as_event"),
                                    ("Kaplan–Meier", "Observed failures only", "Censor as event")):
        subset = [r for r in rows if r["n"] == "360" and r["regime"] == regime and r["method"] == method]
        panel.errorbar([float(r["horizon"]) for r in subset], [float(r["bias"]) for r in subset],
                       yerr=[1.96*float(r["mcse"]) for r in subset], label=label,
                       marker="o", markersize=3.5, color=color, capsize=3)
    panel.axhline(0, color="#39424A", lw=.7, ls="--")
    panel.set_title(title, fontsize=10)
    panel.set_xticks((4, 8, 12))
    panel.set_xlabel("Horizon (days)")
    panel.spines[["top", "right"]].set_visible(False)
panels[0].set_ylabel("Mean error (days)")
fig.legend(*panels[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
fig.tight_layout(rect=[0, .13, 1, 1])
fig.savefig(root / "evidence/bias.png", dpi=150)
