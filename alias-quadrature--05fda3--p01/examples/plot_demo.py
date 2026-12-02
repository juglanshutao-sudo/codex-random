"""Regenerate the teaching figure with matplotlib from the shipped one-mode signal."""
import json
from math import cos, tau
from pathlib import Path
from random import Random
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from quadrature import Signal, compare

signal = Signal.from_record(json.loads((ROOT / "examples/common-blind.json").read_text()))
samples = compare(signal, 32, Random(58411))
navy, red, blue = "#20384c", "#bd4c33", "#127483"
fig, (ax, bx) = plt.subplots(1, 2, figsize=(10, 4.0))
fig.subplots_adjust(left=.075, right=.985, bottom=.265, top=.78, wspace=.28)
fig.suptitle("One cosine, two ways to miss its integral", fontsize=16, color=navy)
xs = [i / (32 * 500) for i in range(501)]
ax.plot([32*x for x in xs], [signal.at(x) for x in xs], color=navy)
ax.scatter([0, .5, 1], [1]*3, color=red, zorder=3, label="fine nodes")
ax.scatter([0, 1], [1]*2, facecolors="none", edgecolors=blue, s=140, zorder=4, label="coarse nodes")
ax.set(xlim=(-.06, 1.06), xlabel="Position in one coarse interval (32x)", ylabel="f(x)",
       title="Both nested grids only see peaks")
s = [i/800 for i in range(801)]
bx.plot(s, [cos(4*tau*t) for t in s], color=navy, label="exact grid mean")
for r, color, marker in [(samples[1], red, "o"), (samples[2], blue, "D")]:
    bx.scatter(r.shifts, r.means, color=color, marker=marker, zorder=3, label=r.method+" shifts")
bx.set(xlabel="Shift in grid spacings", ylabel="16-point mean", title="Fixed shifts hit the same phase")
for axis in (ax, bx):
    axis.axhline(0, ls=":", color="#66737b", lw=1)
    axis.set_ylim(-1.16, 1.18)
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5,-.29), ncol=3, fontsize=8)
fig.savefig(ROOT / "examples/common-blind.png", dpi=150)
