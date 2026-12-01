"""Draw the exact risk crossover exhibit from the certified intervals."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(data):
    with (data/"crossovers.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    fig, ax = plt.subplots(figsize=(7.5, 4.05), layout="constrained")
    for pct, color, marker in ((1,"#006a71","o"), (5,"#b34e27","s")):
        selected = [r for r in rows if int(r["epsilon_percent"]) == pct]
        ns = [int(r["n"]) for r in selected]
        limits = [float(r["approximate"]) for r in selected]
        ax.scatter(limits, ns, s=74, c=color, marker=marker, label=f"{pct}% contamination", zorder=3)
        for limit,n in zip(limits,ns):
            ax.annotate(f"{limit:,.1f}", (limit,n), xytext=(0,10 if pct==1 else -18),
                        textcoords="offset points", ha="center", color=color)
    ax.set(xscale="log", xlim=(2.4, 100000), ylim=(2.5,24), yticks=(5,11,21),
           xlabel="Outlier magnitude A at equal mean squared error (log scale)",
           ylabel="Sample size n", title="At what outlier magnitude does the usual median catch up?")
    ax.grid(axis="x", color="#dddddd")
    ax.spines[["top","right"]].set_visible(False)
    ax.legend(loc="upper left", frameon=False)
    fig.savefig(data/"crossovers.png", dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    draw(parser.parse_args().data)
