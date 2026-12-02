"""Regenerate the batch study figure from archived V1 measurements (Matplotlib 3.10)."""
import csv
import json
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLUE, RED, GREY = "#22637d", "#b65d43", "#52606c"


def data(slot, filename):
    path = next(ROOT.glob(f"*--ef739a--{slot}")) / "evidence" / filename
    with path.open(encoding="utf8", newline="") as handle:
        return json.load(handle) if filename.endswith("json") else list(csv.DictReader(handle))


def draw():
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    for ax in (a, b, c, d):
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(color=GREY)
        ax.grid(axis="y", alpha=.15)
        ax.set_axisbelow(True)

    rows = data("p01", "v1/summary.json")["median_ratios"]
    for order, color in [("shuffled", BLUE), ("reversed", RED)]:
        group = [row for row in rows if row["order"] == order and row["n"] == 1024]
        a.plot(range(len(group)), [r["sparse_over_bit"] for r in group], "o-", color=color, label=order)
    a.set_xticks(range(len(group)), [str(r["R_over_n"]) for r in group])
    a.set_yscale("log")
    a.axhline(1, color=GREY, ls=":", lw=1)
    a.set(title="P01   LCS kernel cost at length 1,024", xlabel="Equal-position pairs per token (sampled levels)", ylabel="Sparse / bit-parallel CPU time")
    a.legend(frameon=False)

    rows = [r for r in data("p02", "summary.csv") if r["budget"] == "128" and r["ratio_exact"]]
    b.bar([r["game"] for r in rows], [float(Fraction(r["ratio_exact"])) for r in rows], color=BLUE, label="Exact risk ratio")
    b.scatter([r["game"] for r in rows], [float(r["ratio_observed"]) for r in rows], color=RED, label="256 repeats", zorder=3)
    b.axhline(1, color=GREY, ls=":")
    b.set(title="P02   Reversing a voting order", ylabel="Paired / independent squared-error risk", xlabel="Game (both risks zero for omitted dictator case)")
    b.legend(frameon=False)

    rows = data("p03", "regimes.csv")
    c.bar(range(len(rows)), [int(r["complex_pair"]) for r in rows], label="Conjugate pair", color=RED)
    c.bar(range(len(rows)), [int(r["merged"]) for r in rows], bottom=[int(r["complex_pair"]) for r in rows], label="Merged real roots", color=BLUE)
    c.set_xticks(range(len(rows)), [r["tau"] for r in rows])
    c.set(title="P03   Loss of distinct real roots", xlabel="Perturbation scale relative to squared half-gap", ylabel="Polynomials out of 48 per level", ylim=(0,48))
    c.legend(frameon=False)

    rows = data("p04", "summary.json")
    labels = list(rows)
    if any("ffd" not in rows[k] for k in labels):
        labels = [k for k in labels if isinstance(rows[k],dict) and "ffd" in rows[k]]
    d.bar(range(len(labels)), [rows[k]["ffd"]["optimal_hits"] for k in labels], color=BLUE)
    d.set_xticks(range(len(labels)), labels)
    d.set(title="P04   Greedy packing versus exact optima", ylabel="Optimal witnesses out of 120", xlabel="Input family (FFD and BFD tied on these 480 cases)", ylim=(0,125))
    fig.savefig(HERE / "studies.png", dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    draw()
