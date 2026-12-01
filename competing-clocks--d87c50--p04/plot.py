"""Render the fleet-level error distribution from the retained paired endpoints."""
import argparse
import csv
import statistics as st
from collections import defaultdict
from pathlib import Path

from clocks import BEARING_RATE, SCENARIOS, exact
from study import HORIZONS


def render(directory, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    groups = defaultdict(list)
    with (directory / "fleets.csv").open(newline="") as src:
        for r in csv.DictReader(src):
            groups[r["scenario"], int(r["horizon"])].append(r)
    colors = ("#157777", "#b35327")
    fig, axes = plt.subplots(1, 3, sharey=True, figsize=(10.8, 4.4))
    titles = ("Strong competition", "Weak competition", "Early test stops")
    for ax, (scenario, (b, _)), title in zip(axes, SCENARIOS.items(), titles):
        grid = [i/20 for i in range(1, 101)]
        asymptote = [100 * (exact(BEARING_RATE, 0, t) - exact(BEARING_RATE, b, t)) for t in grid]
        ax.plot(grid, asymptote, color="#7d7164", lw=1.6, ls="--")
        ax.axhline(0, color="#454545", lw=.8)
        for field, offset, color, marker in zip(("aj", "one_minus_km"), (-.065,.065),
                                               colors, ("o","s")):
            for h in HORIZONS:
                values = [100*(float(r[field])-float(r["truth"])) for r in groups[scenario,h] if r[field]]
                quantiles = st.quantiles(values, n=10, method="inclusive")
                ax.vlines(h+offset, quantiles[0], quantiles[-1], color=color, lw=2)
                ax.plot(h+offset, st.fmean(values), marker, ms=5, color=color)
        ax.set_title(title, loc="left", weight="bold", fontsize=12, pad=9)
        ax.set(xticks=HORIZONS, xlim=(.7,5.3), xlabel="Observation horizon")
        ax.grid(axis="y", alpha=.18)
        ax.spines[["top","right"]].set_visible(False)
    axes[0].set_ylabel("Estimate minus first-failure truth (pp)")
    fig.subplots_adjust(left=.08, right=.99, top=.75, bottom=.29, wspace=.15)
    fig.text(.08,.94,"Which failures count?", size=21, weight="bold")
    fig.text(.08,.84,"Points show mean error; bars span the middle 80% of 512 simulated fleets.",
             size=10, color="#434343")
    handles = [Line2D([0],[0], marker=m, color=c, linestyle="none", label=l)
               for m,c,l in zip(("o","s"),colors,("Aalen–Johansen","1 − Kaplan–Meier"))]
    handles.append(Line2D([0],[0], ls="--", color="#7d7164", label="Analytic bearing-only excess"))
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(.075,.04), ncol=3, frameon=False)
    fig.savefig(output, dpi=150, metadata={"Software":"Competing Clocks"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.directory, args.output)
