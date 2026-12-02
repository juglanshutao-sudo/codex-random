"""Render the fixed-window sweep using Matplotlib; all values come from the CSV rows."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def render(rows, target):
    with plt.rc_context({"svg.hashsalt": "drift-chopper-1", "svg.fonttype": "none",
                         "font.size": 10, "axes.spines.top": False, "axes.spines.right": False}):
        fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.6))
        fig.subplots_adjust(left=.09, right=.98, bottom=.21, top=.72, wspace=.32)
        fig.text(.09, .92, "Polarity reversal under a fixed observation window",
                 fontsize=18, fontweight="bold", color="#182d38")
        fig.text(.09, .84, "Four readings over 3 s. Both interior readings move earlier by the same amount.",
                 color="#38525c")
        x = [r["shift_s"] for r in rows]
        for ax, suffix, title, unit in zip(
                axes, ["linear_s", "var_factor"], ["Residual linear drift", "White-noise variance"],
                ["Bias at a slope of 1 µV/s (µV)", "Estimator variance at σ = 1 µV (µV²)"]):
            for prefix, label, color, style in [
                ("equal", "ABBA, equal weights", "#b74e29", "--"),
                ("clock", "ABBA, timestamp weights", "#066b74", "-")
            ]:
                ax.plot(x, [r[prefix+"_"+suffix] for r in rows], label=label,
                        color=color, linestyle=style, linewidth=2.6)
            ax.set_title(title, loc="left", fontweight="bold")
            ax.set_xlabel("Advance of interior readings (s)")
            ax.set_ylabel(unit)
            ax.grid(axis="y", color="#dae2e5", linewidth=.7)
            ax.yaxis.set_major_locator(MaxNLocator(5))
            ax.set_xlim(0, .9)
        axes[0].legend(frameon=False, loc="upper left", fontsize=9)
        fig.savefig(target, format="svg", metadata={"Date": None})
        plt.close(fig)
