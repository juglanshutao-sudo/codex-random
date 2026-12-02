"""Optional publication figure. Requires Matplotlib; the model uses the standard library."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from routing import Reach, continuous_segment


def draw(source, destination):
    with source.open() as stream:
        samples = list(csv.DictReader(stream))
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10, "savefig.facecolor":"white"}):
        fig, axes = plt.subplots(1, 2, figsize=(10.3, 4), sharey=True)
        fig.subplots_adjust(left=.08, right=.985, top=.75, bottom=.18, wspace=.14)
        fig.text(.08, .95, "When does the first negative flow arrive?", fontsize=18,
                 va="top", fontweight="bold", color="#172e3a")
        fig.text(.08, .84, "Single reach  ·  K = 4 h  ·  X = 0.25  ·  Unit pulse at step 1",
                 color="#365366")
        for ax, dt, first in zip(axes, (1., 8.), (1, 3)):
            rows = [r for r in samples if r["event"] == "pulse" and float(r["dt_h"]) == dt]
            rows = rows[:6]
            steps = [int(r["step"]) for r in rows]
            inlet = [float(r["in_m3_s"]) for r in rows]
            outlet = [float(r["out_m3_s"]) for r in rows]
            reach = Reach(4, .25, dt)
            t, exact = [], []
            for i in range(1, len(rows)):
                q0 = float(rows[i-1]["exact_m3_s"])
                for j in range(65):
                    fraction = j / 64
                    t.append(i-1 + fraction)
                    exact.append(continuous_segment(reach, inlet[i-1], inlet[i], q0, fraction*dt))
            ax.axhspan(-.25, 0, color="#faf0e7")
            ax.axhline(0, color="#8c9293", lw=.8)
            ax.plot(steps, inlet, "--", color="#8a96a4", lw=1.3)
            ax.plot(t, exact, color="#17796c", lw=2)
            ax.plot(steps, outlet, color="#193c69", marker="o", lw=1, markersize=5)
            ax.scatter([first], [outlet[first]], color="#b54518", s=42, zorder=5)
            ax.annotate(f"{outlet[first]:.3f}", (first, outlet[first]),
                        xytext=(8,-7), textcoords="offset points", color="#923916", fontsize=10)
            ax.set_title(f"Δt = {dt:g} h   /   first negative at step {first}", fontsize=11,
                         color="#172e3a", loc="left", pad=9)
            ax.set(xlim=(-.1,5.1), ylim=(-.26,1.06), xticks=range(6), xlabel="Step since start")
            ax.spines[["top","right"]].set_visible(False)
            ax.spines[["bottom","left"]].set_color("#9aa3ac")
        axes[0].set_ylabel("Discharge (m³/s)")
        handles=[Line2D([],[],color="#8a96a4",ls="--",label="Input ramp"),
                 Line2D([],[],color="#17796c",label="Continuous solution"),
                 Line2D([],[],color="#193c69",marker="o",label="Routed samples")]
        fig.legend(handles=handles, loc="lower right", bbox_to_anchor=(.96,-.006), ncol=3,
                   frameon=False, fontsize=9)
        fig.savefig(destination, dpi=150)
        plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("samples", type=Path)
    p.add_argument("figure", type=Path)
    a = p.parse_args()
    draw(a.samples, a.figure)
