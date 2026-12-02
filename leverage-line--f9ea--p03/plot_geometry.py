"""Optional figure renderer. Install matplotlib only to rebuild the supplied PNG."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from calibration import Design, fits
from sensitivity import ARMS, geometry


def render(output):
    figure, axes = plt.subplots(2, 3, figsize=(11.5, 5.8), sharey="row", layout="constrained")
    colors = {"OLS": "#964b1b", "Theil-Sen": "#276491", "Siegel": "#008868"}
    titles = ("One-sided wrong line", "Two-sided, signed shifts fixed", "Two-sided, wrong line fixed")
    design = Design.generate(0)
    for column, (arm, title) in enumerate(zip(ARMS, titles)):
        points = geometry(design, 14, arm)
        lines = fits(points)
        for row, domain in enumerate(((-10.5, 10.5), (-1.05, 1.05))):
            ax = axes[row, column]
            for selected, color, marker, label in [(False, "#3b4148", "o", "Clean"),
                                                   (True, "#b84557", "x", "Changed")]:
                pset = [p for p in points if p.moved_or_shifted == selected]
                ax.scatter([p.x for p in pset], [p.y for p in pset], color=color,
                           s=13 if selected else 9, marker=marker, label=label, zorder=4)
            ax.plot(domain, [0.5 + 1.5*x for x in domain], "k--", lw=1.2, label="Truth")
            for name, line in lines.items():
                ax.plot(domain, [line.at(x) for x in domain], color=colors[name], lw=1.4, label=name)
            ax.set_xlim(domain)
            ax.set_ylim((-57, 29) if row == 0 else (-4, 4))
            ax.grid(alpha=0.18)
            ax.spines[["top", "right"]].set_visible(False)
        axes[0, column].set_title(title, fontsize=11)
        axes[1, column].set_xlabel("Reference input")
    axes[0, 0].set_ylabel("Response · full sample")
    axes[1, 0].set_ylabel("Response · working range")
    figure.suptitle("Fitting 41 calibration points with 14 shifted responses · seed 0", fontsize=14)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    figure.legend(handles, labels, ncol=6, loc="outside lower center", frameon=False)
    figure.savefig(output, dpi=140)
    plt.close(figure)


if __name__ == "__main__":
    render(Path(__file__).parent / "evidence" / "geometry.png")
