"""Optional plot reproduction. Input is the two saved per-second trace files."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    here = Path(__file__).resolve().parent
    colors = {"plain": "#5e536d", "conditional": "#b25014", "tracking": "#007968"}
    fig, axes = plt.subplots(2, 2, figsize=(11.6, 6.3), sharex="col",
                             gridspec_kw={"height_ratios": [2.1, 1]})
    examples = (("long-trace", 420, "420 s demand · clean delayed heater"),
                ("brief-trace", 30, "30 s demand · noisy, faster heater"))
    for column, (name, switch, title) in enumerate(examples):
        with (here / "evidence" / (name + ".csv")).open(newline="") as f:
            rows = list(csv.DictReader(f))
        upper, lower = axes[:, column]
        upper.set_title(title, fontsize=12, loc="left", weight="bold", pad=9)
        for kind, color in colors.items():
            subset = [r for r in rows if r["strategy"] == kind and int(r["time_s"]) >= switch - 80]
            x = [int(r["time_s"]) - switch for r in subset]
            upper.plot(x, [float(r["true_c"]) for r in subset], color=color, label=kind, lw=2)
            lower.plot(x, [float(r["limited_pct"]) for r in subset], color=color, lw=1.4)
        upper.step(x, [float(r["target_c"]) for r in subset], color="#222222", ls=":",
                   where="post", label="setpoint", lw=1.4)
        upper.set_ylim(20, 85)
        lower.set_ylim(-4, 54)
        lower.set_xlabel("Seconds from switch to 45 °C")
        for ax in (upper, lower):
            ax.axvline(0, color="#777777", ls="--", lw=.8)
            ax.grid(axis="y", alpha=.2)
            ax.spines[["right", "top"]].set_visible(False)
    axes[0, 0].set_ylabel("Temperature (°C)")
    axes[1, 0].set_ylabel("Heater command (%)")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center",
               bbox_to_anchor=(.5, .96), ncols=4, frameon=False)
    fig.suptitle("Recovery after an unreachable setpoint", fontsize=17, weight="bold", y=1)
    fig.tight_layout(rect=(0, 0, 1, .89))
    fig.savefig(here / "evidence" / "recovery.png", dpi=135)


if __name__ == "__main__":
    main()
