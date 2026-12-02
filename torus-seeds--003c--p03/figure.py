"""Publication-style view of the fixed example and paired ensemble means."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from measures import power

COLORS = {"bridson": "#276b72", "global": "#a54b32"}
NAMES = {"bridson": "Bridson", "global": "Global rejection"}


def render(example, summary, seed, radius, path):
    caps = sorted({cap for cap, _ in example})
    fig, axes = plt.subplots(2, 3, figsize=(11, 7), layout="constrained")
    fig.suptitle(f"Finite-budget sampling on the torus  ·  minimum spacing {radius:g}",
                 fontsize=17)
    for col, method in enumerate(("bridson", "global")):
        ax = axes[0, col]
        points = np.array(example[caps[0], method])
        ax.scatter(*points.T, s=15, c=COLORS[method], edgecolors="none")
        ax.set(xlim=(0, 1), ylim=(0, 1), aspect="equal", xticks=[0, .5, 1],
               yticks=[0, .5, 1], xlabel="Unit torus x",
               title=f"{NAMES[method]} · {len(points)} points\ncap {caps[0]:,} · seed {seed}")
        ax = axes[1, col]
        spectrum = power(example[caps[-1], method])
        spectrum[12, 12] = np.nan
        im = ax.imshow(spectrum.T, origin="lower", extent=(-12.5, 12.5, -12.5, 12.5),
                       vmin=0, vmax=3, cmap="magma", interpolation="nearest")
        ax.set(title=f"{NAMES[method]} · point spectrum\ncap {caps[-1]:,} · seed {seed}",
               xlabel="Horizontal cycles per unit", xticks=[-12, 0, 12], yticks=[-12, 0, 12])
    axes[0, 0].set_ylabel("Unit torus y")
    axes[1, 0].set_ylabel("Vertical cycles per unit")
    fig.colorbar(im, ax=list(axes[1, :2]), location="bottom", shrink=0.67, pad=0.07,
                 label="Normalized power (DC omitted, values ≥3 clipped)")
    for ax, metric, label in zip(axes[:, 2], ["count", "sector_cv"],
                                 ["Accepted points", "Angular sector CV"]):
        sub = [r for r in summary if r["metric"] == metric]
        for method in NAMES:
            ax.plot(range(len(caps)), [r[method] for r in sub], marker="o",
                    label=NAMES[method], color=COLORS[method])
        ax.set(xticks=range(len(caps)), xticklabels=[f"{n:,}" for n in caps],
               xlabel="Proposal cap", ylabel=label, title=f"Mean across {sub[0]['pairs']} paired seeds")
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0, 2].legend(loc="lower right", fontsize=8)
    fig.savefig(path, dpi=130, metadata={"Software": "Torus Seeds"})
    plt.close(fig)
