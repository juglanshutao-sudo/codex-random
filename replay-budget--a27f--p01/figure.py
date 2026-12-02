"""Render the 48-step uncertainty experiment (optional Matplotlib dependency)."""
import csv
from pathlib import Path
from statistics import mean
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    with Path("evidence/uncertain-trials.csv").open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["n"] == "48"]

    def expected(policy, assumed, actual):
        sample = [r for r in rows if (r["policy"], int(r["assumed_quarters"])) == (policy, assumed)]
        return mean((actual * (int(r["valid_starts"]) - 1) * int(r["replay_if_correct"])
                     + (4 - actual) * int(r["sum_replay_if_wrong"])) / int(r["expected_denominator"])
                    for r in sample)

    levels = [0, 0.25, 0.5, 0.75, 1]
    fig, (curve, grid) = plt.subplots(1, 2, figsize=(10, 4.5), layout="constrained",
                                      gridspec_kw={"width_ratios": [1.15, 1]})
    for policy, label, color, marker in [("periodic", "Periodic", "#687795", ""),
                                         ("trust", "Trust predicted onset", "#b95128", "o"),
                                         ("calibrated", "Calibrated", "#106c64", "s")]:
        curve.plot(levels, [expected(policy, q, q) for q in range(5)], color=color,
                   marker=marker, linestyle="--" if policy == "periodic" else "-", label=label)
    curve.set(xlabel="Probability of correct forecast", ylabel="Expected replay microsteps",
              title="What does the forecast save?", xticks=levels)
    curve.grid(axis="y", alpha=.2)
    curve.legend(frameon=False, fontsize=9)
    curve.spines[["top", "right"]].set_visible(False)
    matrix = [[expected("calibrated", a, r) for r in range(5)] for a in range(5)]
    grid.imshow(matrix, cmap="YlGnBu", vmin=600, vmax=1500)
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            grid.text(j, i, f"{value:.0f}", ha="center", va="center",
                      color="white" if value > 1170 else "#14262e")
    grid.set(xticks=range(5), xticklabels=levels, yticks=range(5), yticklabels=levels,
             xlabel="Actual reliability", ylabel="Assumed reliability",
             title="Replay under a misspecified forecast")
    fig.suptitle("Two static checkpoints on a 48-step chain", fontsize=14)
    fig.savefig("evidence/forecast.png", dpi=160)


if __name__ == "__main__":
    main()
