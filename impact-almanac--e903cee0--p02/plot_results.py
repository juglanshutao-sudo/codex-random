"""Render the published figure from the saved CSV files; matplotlib is optional."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load_rows(path):
    with path.open() as source:
        return list(csv.DictReader(source))


def render(data, output):
    rows = load_rows(data / "events.csv")
    cases = load_rows(data / "cases.csv")
    case_id = "h0.5_g1.0_e0.5_s0.06"
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.1), layout="constrained")
    for method, color, marker in (("localized", "#22675e", "o"), ("projected", "#b34822", "x")):
        hits = [r for r in rows if r["case"] == case_id and r["method"] == method]
        left.scatter([float(r["time_s"]) for r in hits], [2*float(r["energy_j"]) for r in hits],
                     s=27, c=color, label=method.title(), marker=marker, zorder=3)
    left.axvline(3, color="#58656d", ls="--", lw=1.1, label="Exact rest")
    left.set(yscale="log", ylim=(1e-5, 1), xlim=(.9, 3.8), xlabel="Time / first drop time",
             ylabel="Rebound energy / release energy", title="Rebounds through physical rest")
    left.legend(frameon=False, fontsize=9)
    coarse = [r for r in cases if r["case"].startswith("h0.5_g1.0_e0.5_") and r["method"]=="projected"]
    x = [float(r["dt_s"]) for r in coarse]
    right.plot(x, x, "--", color="#58656d", label="One-step delay bound")
    right.plot(x, [float(r["first_time_error_t0"]) for r in coarse], "o-", color="#b34822",
               label="Recorded first delay")
    right.set(xlabel="Step / first drop time", ylabel="Delay / first drop time",
              xlim=(.33,0), ylim=(0,.33), title="Refinement changes grid phase")
    right.legend(frameon=False, fontsize=9)
    for ax in (left, right):
        ax.grid(axis="y", alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.data, args.output)
