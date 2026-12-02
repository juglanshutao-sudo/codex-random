"""Draw two diagnostics from stored rows. Requires matplotlib."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def main():
    directory = Path("results")
    sweep = [r for r in read(directory/"sweep.csv") if r["ratio"] == "1/2" and r["scale"] == "0"]
    sensitivity = [r for r in read(directory/"sensitivity.csv") if r["ratio"] == "1/2"
                   and float(r["requested_gap_over_R"]) > 0]
    from fractions import Fraction
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
    for name, color in zip(("acos", "atan2", "series"), ("#a83b17", "#8166a8", "#116c72")):
        valid = [r for r in sweep if r[name+"_rel"] and float(r[name+"_rel"]) > 0]
        left.semilogy([int(r["k"]) for r in valid], [float(r[name+"_rel"]) for r in valid],
                      "o-", markersize=3.4, label=name, color=color, linewidth=1.4)
    left.axvspan(52, 56, color="#eeeae0")
    left.set(title="A. Formula error at represented inputs", xlabel="Gap exponent k     (g/r = 2⁻ᵏ)",
             ylabel="Absolute relative area error", xlim=(1, 56))
    left.legend(frameon=False)
    right.axhline(0, color="#b5b5b5", lw=1)
    right.scatter([float(Fraction(r["requested_gap_lower_ulps"])) for r in sensitivity],
                  [float(r["input_rel_signed"]) for r in sensitivity], color="#116c72")
    right.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    right.set(title="B. Input rounding alone", xlabel="Requested gap in lower-side spacings",
              ylabel="Signed relative area change")
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
    fig.suptitle("External disk contact     R = 1, r = 1/2", fontweight="bold")
    fig.savefig(directory/"diagnostic.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
