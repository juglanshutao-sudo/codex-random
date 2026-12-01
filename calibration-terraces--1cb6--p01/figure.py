"""Render the static figure from the same fits and summaries used by the CLI."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from calibration import GRID, KNOTS, SHAPES, fit, interpolate, observe, transfer


def render(summary, target):
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none",
                         "svg.hashsalt": "calibration-terraces", "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": "#a8b2ad",
                         "text.color": "#192b24", "axes.labelcolor": "#293f35"})
    fig = plt.figure(figsize=(12, 6.2), facecolor="#fafbf8", layout="constrained")
    axes = fig.subplots(1, 2, width_ratios=[1.65, 1])
    fig.suptitle("Noisy standards on a calibration plateau", fontsize=20, weight="bold")
    for ax in axes:
        ax.set_facecolor("#fafbf8")
        ax.grid(axis="y", color="#dfe5de", linewidth=.8)
        ax.set_axisbelow(True)
    ax = axes[0]
    fit0 = fit(observe(0, "A"))
    a, b = SHAPES["A"]
    ax.axvspan(a, b, color="#e4ede0", zorder=0)
    ax.plot(KNOTS, fit0["raw"], color="#777d83", lw=1.3, marker="o", ms=3.4,
            label="Unconstrained knot means")
    ax.plot(GRID, interpolate(KNOTS, fit0["precision"], GRID), color="#007956",
            lw=2.5, label="Precision-weighted isotonic")
    ax.plot(GRID, [transfer(x, SHAPES["A"]) for x in GRID], color="#222822",
            linestyle=(0, (3, 2)), lw=1.5, label="Generating response")
    ax.set(title="A   One calibration run · curve A, seed 0", xlabel="Normalized standard",
           ylabel="Normalized response", xlim=(0, 1))
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    ax = axes[1]
    ax.axvline(.15, color="#68746d", ls="--", lw=1.2, label="Stationary target")
    ax.axvline(0, color="#a4afa7", lw=1)
    scenarios = [("A", "Curve A"), ("B", "Curve B"), ("shift", "Shifted")]
    for y, (scenario, _) in enumerate(scenarios):
        for key, shift, color, marker, label in [
            ("precision_vs_raw", .12, "#007956", "o", "vs. unconstrained"),
            ("precision_vs_equal", -.12, "#b76416", "D", "vs. equal-weight")]:
            item = summary["scenarios"][scenario][key]
            ax.plot([item["lo"], item["hi"]], [y + shift] * 2, color=color, lw=2)
            ax.plot(item["gain"], y + shift, marker=marker, color=color, ms=7,
                    label=label if y == 0 else None)
    ax.set_yticks(range(len(scenarios)), [label for _, label in scenarios])
    ax.set_ylim(2.7, -.5)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set(title="B   Gain in mean RMSE", xlabel="Relative reduction with precision weights")
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    fig.text(.01, -.02, "B shows paired 95% percentile intervals across 80 runs. "
             "Shifted runs reuse curve A calibration after the physical plateau moves.", fontsize=9)
    fig.savefig(target, format="svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)
