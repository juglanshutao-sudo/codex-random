"""Optional: render the example VCD without a graphical viewer (Matplotlib)."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify_vcd import edges

waves = edges((HERE / "reconvergent.vcd").read_text())
names = ["sel", "fast", "slow", "out_t", "out_i"]
fig, axes = plt.subplots(len(names), 1, sharex=True, figsize=(7.6, 3.8))
for ax, name in zip(axes, names):
    points = waves[name] + [(26, waves[name][-1][1])]
    ts, vs = zip(*points)
    color = {"out_i": "#15745a", "out_t": "#a24322"}.get(name, "#25496a")
    ax.step(ts, vs, where="post", color=color, linewidth=2)
    ax.axvspan(14, 16, color="#edb95a", alpha=.18)
    ax.set(ylim=(-0.3, 1.3), yticks=[0, 1], xlim=(0, 26))
    ax.set_ylabel(name, rotation=0, ha="right", va="center")
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.tick_params(labelsize=8, length=2)
axes[0].set_title("One selector edge, two gate-delay models", loc="left", fontsize=13)
axes[-1].set_xticks(range(0, 27, 2))
axes[-1].set_xlabel("Time (ns)")
fig.tight_layout(h_pad=.18)
fig.savefig(HERE / "waveform.png", dpi=140)
