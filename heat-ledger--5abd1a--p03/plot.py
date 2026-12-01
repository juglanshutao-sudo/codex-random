"""Render the published tables. Optional plotting dependency: matplotlib 3.10.8."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def rows(name):
    with Path("data", name).open() as stream:
        return list(csv.DictReader(stream))


def main():
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.3), layout="constrained")
    colors = {"FE": "#107967", "BE": "#a64620"}
    grid = rows("refinement.csv")
    for method in colors:
        for r, label, marker, style in ((1/6, "1/6", "o", "-"), (.5, "1/2", "s", "--")):
            subset = [x for x in grid if x["method"] == method and float(x["r"]) == r]
            left.loglog([int(x["cells"]) for x in subset], [float(x["pde_error"]) for x in subset],
                        marker=marker, linestyle=style, label=f"{method}, r = {label}", color=colors[method])
    left.set(xlabel="Grid intervals N", ylabel="Final error / initial norm", title="Low-frequency mode (k = 3)",
             xticks=[16, 32, 64, 128, 256], xticklabels=["16","32","64","128","256"])
    amplitudes = rows("perturbation.csv")
    for method in colors:
        subset = [x for x in amplitudes if x["method"] == method]
        right.semilogy(range(len(subset)), [float(x["pde_error"]) for x in subset],
                       color=colors[method], marker="o", label=method)
    right.set(xlabel="Initial amplitude of shortest wave", ylabel="Final error / initial norm",
              title="Same 17 kernel sweeps (N = 32)", xticks=range(7),
              xticklabels=["0", "1e−12", "1e−10", "1e−8", "1e−6", "1e−4", "1e−2"])
    for ax in (left, right):
        ax.tick_params(labelsize=8)
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", alpha=.22)
        ax.legend(frameon=False, fontsize=8)
    fig.savefig("evidence/refinement.png", dpi=180)


if __name__ == "__main__":
    main()
