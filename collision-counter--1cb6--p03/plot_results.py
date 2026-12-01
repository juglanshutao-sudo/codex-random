"""Render the precision and order comparisons from the CSV/JSON evidence."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render(base):
    with (base / "main/summary.csv").open() as source:
        rows = {r["tier"]: r for r in csv.DictReader(source) if r["order"] == "shuffled"}
    results = [json.loads((base / sub / "results.json").read_text()) for sub in ("w16", "main", "w64")]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 3.7), layout="constrained")
    labels = ["Rare (2)", "Middle (11)", "Heavy (64)"]
    colors = ["#586575", "#147564"]
    for i, (method, name) in enumerate([("standard", "Standard"), ("conservative", "Conservative")]):
        vals = [float(rows[key][method + "_mae"]) for key in ("rare", "middle", "heavy")]
        bars = ax.bar([j + (i - 0.5) * 0.35 for j in range(3)], vals, 0.34, color=colors[i], label=name)
        ax.bar_label(bars, fmt="%.1f", padding=3, size=9)
    ax.set(xticks=range(3), xticklabels=labels, ylabel="Extra counts per key (mean)", ylim=(0, 21),
           title="Shuffled arrivals · width 32")
    ax.legend(frameon=False, loc="upper right")
    shares = [100 * r["h2_share"] for r in results]
    bars = bx.bar(range(3), shares, 0.48, color="#ac6134")
    bx.bar_label(bars, fmt="%.1f%%", padding=3, size=10)
    bx.set(xticks=range(3), xticklabels=[str(r["width"]) for r in results],
           xlabel="Counters per row", ylabel="Keys with a changed estimate (%)", ylim=(0, 105),
           title="Rare-first vs. heavy-first · conservative")
    for axis in (ax, bx):
        axis.spines[["right", "top"]].set_visible(False)
        axis.yaxis.grid(alpha=0.2)
        axis.set_axisbelow(True)
    fig.savefig(base / "collision-errors.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path("evidence"))
    render(parser.parse_args().evidence)
