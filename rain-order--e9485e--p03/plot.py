"""Draw the included figure (optional dependency: matplotlib)."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read(path):
    with path.open() as source:
        return list(csv.DictReader(source))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path(__file__).resolve().parent / "results")
    args = parser.parse_args()
    trace = read(args.results / "minutes.csv")
    grid = read(args.results / "sensitivity.csv")
    fig, (curve, matrix) = plt.subplots(1, 2, figsize=(11.5, 4.65), layout="constrained",
                                         gridspec_kw={"width_ratios": [1, 1.2]})
    for event, label, color, style in (("late", "Late burst", "#ab492a", "-"),
                                       ("early", "Early burst", "#22698a", "--"),
                                       ("uniform", "Uniform rain", "#4e5457", ":")):
        records = [row for row in trace if row["storm"] == event and row["model"] == "green_ampt"]
        curve.plot([0] + [int(row["end_min"]) for row in records],
                   [0] + [float(row["runoff_mm"]) for row in records],
                   color=color, linestyle=style, label=label, linewidth=2.5)
    curve.set(title="Cumulative rainfall excess", xlabel="Time from rainfall onset (min)",
              ylabel="Excess depth (mm)", ylim=(0, None))
    curve.legend(frameon=False, loc="upper left")
    curve.grid(axis="y", alpha=.2)
    conductivities = sorted({float(row["conductivity_mm_h"]) for row in grid})
    deficits = sorted({float(row["moisture_deficit"]) for row in grid})
    values = {(float(row["conductivity_mm_h"]), float(row["moisture_deficit"])):
              float(row["difference_mm"]) for row in grid}
    colors = matrix.imshow([[values[k, d] for k in conductivities] for d in deficits],
                           origin="lower", aspect="auto", cmap="viridis", vmin=0)
    matrix.set_xticks(range(len(conductivities)), labels=[f"{k:g}" for k in conductivities],
                      rotation=45, ha="right")
    matrix.set_yticks(range(len(deficits)), labels=[f"{d:g}" for d in deficits])
    matrix.set(title="Late minus early rainfall excess", xlabel="Conductivity (mm/h, sampled values)",
               ylabel="Initial moisture deficit (fraction)")
    fig.colorbar(colors, ax=matrix, label="Difference (mm)", shrink=.85)
    fig.savefig(args.results / "experiment.png", dpi=175)
    plt.close(fig)


if __name__ == "__main__":
    main()
