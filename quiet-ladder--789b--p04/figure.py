"""Render the measured curve directly from pooled powers."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(rows, path):
    x = [r["peak_dbfs"] for r in rows]
    fig, axes = plt.subplots(2, 1, figsize=(8.25, 5.9), sharex=True,
                             gridspec_kw={"height_ratios": [2.25, 1]}, layout="constrained")
    palette = {"linear": "#005d79", "mulaw": "#a84c0b"}
    for ax in axes:
        ax.axvspan(0, 6, color="#f3e1dc")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e5e3df")
        ax.set_xlim(-72, 6)
    for method in ("linear","mulaw"):
        axes[0].plot(x, [r[method+"_sqnr"] for r in rows], color=palette[method],
                     ls="-" if method == "linear" else "--", lw=2.2,
                     label="Linear" if method == "linear" else "µ-law")
    axes[0].set_title("Eight bits across a 78 dB input sweep", loc="left", fontsize=16)
    axes[0].set_ylabel("Signal / total error (dB)")
    axes[0].legend(loc="lower right", frameon=False)
    axes[1].axhline(0, color="#5d615f", linewidth=1)
    axes[1].plot(x, [r["mulaw_minus_linear_db"] for r in rows], color="#473b5c", lw=2)
    axes[1].set_ylabel("µ-law gain (dB)")
    axes[1].set_xlabel("Sine peak level (dBFS)   ·   shaded area exceeds full scale")
    axes[1].set_xticks([-72,-60,-48,-36,-24,-12,0,6])
    fig.savefig(path, dpi=145)
    plt.close(fig)
