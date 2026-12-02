"""Render empirical and finite-Gaussian precision from the evidence tables."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(summary, output, moments=None):
    with summary.open(newline="", encoding="utf-8") as stream:
        rows = {(r["model"], int(r["m"]), r["method"]): r for r in csv.DictReader(stream)}
    scales = sorted({m for _, m, _ in rows})
    if moments is None:
        from clockscatter import Trace
        from experiment import LENGTH
        from theory import gaussian_moments

        trace = Trace([0] * LENGTH)
        exact = {}
        for model in ("white", "walk"):
            for m in scales:
                for method in ("overlap", "aligned"):
                    result = gaussian_moments(trace, m, method, model)
                    exact[model, m, method] = (float(result.estimator_variance),
                                               float(result.effective_df))
    else:
        with moments.open(encoding="utf-8", newline="") as stream:
            exact = {(r["scenario"], int(r["m"]), r["method"]):
                     (float(r["theory_estimator_variance"]), float(r["effective_df"]))
                     for r in csv.DictReader(stream) if r["theory_estimator_variance"]}

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.9), layout="constrained")
    for model, name, color, marker in (("white", "White FM", "#126e72", "o"),
                                        ("walk", "Random-walk FM", "#944516", "s")):
        measured = [float(rows[model, m, "overlap"]["estimator_variance"]) /
                    float(rows[model, m, "aligned"]["estimator_variance"]) for m in scales]
        predicted = [exact[model, m, "overlap"][0] / exact[model, m, "aligned"][0]
                     for m in scales]
        axes[0].plot(scales, predicted, lw=2, color=color, label=f"{name} · exact")
        axes[0].plot(scales, measured, ls="none", marker=marker, color=color, label=f"{name} · simulated")
        axes[1].plot(scales, [exact[model, m, "overlap"][1] for m in scales],
                     marker=marker, color=color, label=f"{name} · effective df")
    axes[0].axhline(1, ls=":", lw=1, c="#666666")
    axes[0].set(title="Precision on the same 256 samples",
                ylabel="Estimator variance ratio (overlap / aligned)")
    axes[1].plot(scales, [int(rows["white", m, "overlap"]["min_pairs"]) for m in scales],
                 color="#454545", ls="--", label="Overlapping terms")
    axes[1].set(title="Information in overlapping terms", ylabel="Count or effective degrees of freedom",
                yscale="log")
    for ax in axes:
        ax.set_xscale("log", base=2)
        ax.set_xticks(scales, labels=scales)
        ax.set_xlabel("Averaging time (s)")
        ax.grid(color="#ddd", lw=0.6, axis="y")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8.5)
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--moments", type=Path, help="V3 comparison CSV; otherwise calculate moments")
    args = parser.parse_args()
    draw(args.summary, args.output, args.moments)
