"""Export a publication-sized section plate and signed stability curve."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
from matplotlib.ticker import MaxNLocator

INK = "#18383f"
SEA = "#087e83"
LIGHT = "#b9e0db"
RUST = "#ad4f29"
GRID = "#dfe6df"


def render(path, case, samples, state, events):
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10,
                         "text.color": INK, "axes.labelcolor": INK,
                         "xtick.color": INK, "ytick.color": INK,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "text.parse_math": False}):
        fig = plt.figure(figsize=(12.2, 5.7), facecolor="#fafbf6")
        try:
            fig.text(.067, .905, case.name, size=21, weight="semibold")
            fig.text(.068, .85, f"Fixed displaced area {case.target:g} m²   /   "
                     f"Body-frame G ({case.gravity[0]:g}, {case.gravity[1]:g}) m", size=11)
            grid = fig.add_gridspec(1, 2, left=.067, right=.965, top=.73, bottom=.23,
                                    wspace=.24, width_ratios=(1.1, 1))
            ax, curve = fig.add_subplot(grid[0]), fig.add_subplot(grid[1])
            for panel in (ax, curve):
                panel.set_facecolor("#fafbf6")
                panel.spines[["bottom", "left"]].set_color("#acb8af")
                panel.tick_params(length=3)
                panel.set_axisbelow(True)
                panel.grid(True, color=GRID, lw=.6)
            draw_section(ax, state)
            ax.set_title(f"Heeled section   {state.heel:+g}°", loc="left", pad=12)
            ax.set_xlabel("Earth-frame x (m)")
            ax.set_ylabel("Earth-frame z (m)")
            xs, ys = [s.heel for s in samples], [s.gz for s in samples]
            curve.axhline(0, lw=.9, color=INK)
            curve.plot(xs, ys, color=SEA, lw=2.4, marker="." if len(xs) < 6 else None)
            if xs[0] <= state.heel <= xs[-1]:
                curve.axvline(state.heel, color=RUST, lw=.9, ls=":")
                curve.scatter([state.heel], [state.gz], color=RUST, zorder=5, s=38)
            for status, marker, color in (("stable", "o", SEA), ("unstable", "x", RUST)):
                angles = [e["heel_deg"] for e in events if e["classification"] == status]
                if angles:
                    curve.scatter(angles, [0] * len(angles), s=26, marker=marker, color=color,
                                  zorder=6, label=f"{status.title()} equilibrium")
            if curve.get_legend_handles_labels()[0]:
                curve.legend(frameon=False, fontsize=8, loc="best", handlelength=1)
            curve.set_title("Signed righting arm", loc="left", pad=12)
            curve.set_xlabel("Heel (deg)   /   positive lowers +x")
            curve.set_ylabel("GZ (m)")
            curve.xaxis.set_major_locator(MaxNLocator(nbins=7))
            curve.yaxis.set_major_locator(MaxNLocator(nbins=6))
            fig.text(.067, .075, f"At {state.heel:+g}°   Waterline {state.water_z:+.3f} m     "
                     f"B ({state.b[0]:+.3f}, {state.b[1]:+.3f}) m     "
                     f"GZ {state.gz:+.3f} m", size=11, weight="semibold")
            fig.savefig(Path(path), dpi=150, facecolor=fig.get_facecolor())
        finally:
            plt.close(fig)


def draw_section(ax, state):
    ax.add_patch(Polygon(state.hull, closed=True, facecolor="#f2e3ca", edgecolor="none"))
    ax.add_patch(Polygon(state.wet, closed=True, facecolor=LIGHT, edgecolor="none"))
    outline = state.hull + state.hull[:1]
    ax.plot(*zip(*outline), color=INK, lw=1.7)
    ax.axhline(state.water_z, color=SEA, ls=":", lw=.9)
    for left, right in state.spans:
        ax.plot((left, right), [state.water_z] * 2, color=SEA, lw=2.2)
    bx, bz = state.b
    gx, gz = state.g
    ax.plot((bx, bx, gx), (bz, gz, gz), ls="--", color=RUST, lw=1.15)
    ax.scatter([bx], [bz], marker="o", s=48, color=SEA, edgecolor="white", zorder=5)
    ax.scatter([gx], [gz], marker="D", s=44, color=RUST, edgecolor="white", zorder=5)
    handles = [Line2D([], [], marker="o", color=SEA, ls="", label="B  Buoyancy"),
               Line2D([], [], marker="D", color=RUST, ls="", label="G  Gravity")]
    ax.legend(handles=handles, loc="lower right", bbox_to_anchor=(.965, .054),
              bbox_transform=ax.figure.transFigure, ncol=2,
              frameon=False, handlelength=.7, columnspacing=1.4, fontsize=8)
    ax.set_aspect("equal", adjustable="box")
    ax.margins(x=.07, y=.13)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=6))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
