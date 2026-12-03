"""Render a four-panel scientific figure from frozen trial arrays."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

LABELS = ["Photon split", "Two fixed exposures", "Shift / register", "Repeat shift / register"]
COLORS = ["#1d5a78", "#b76b20", "#017b61", "#764d8b"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("data", type=Path)
    p.add_argument("output", type=Path, help="output PNG, PDF or SVG")
    args = p.parse_args()
    manifest = json.loads((args.data/"manifest.json").read_text())
    cfg = manifest["config"]
    cells = manifest["cells"]
    cell = next(c for c in cells if not c["flat"] and
                [c["size"], c["dose"], c["amplitude"]] == cfg["primary"])
    n, dose, amp = cfg["primary"]
    with np.load(args.data/cell["cell"]) as src:
        curves = src["frc"]
    with (args.data/"summary.csv").open() as f:
        entries = list(csv.DictReader(f))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titlelocation": "left"})
    fig, axes = plt.subplots(2, 2, figsize=(12.4, 8.4))
    fig.subplots_adjust(left=.10, right=.96, bottom=.085, top=.84, hspace=.54, wspace=.28)
    fig.text(.10, .95, "A detector stripe beyond the optical cutoff", fontsize=22, weight="bold")
    fig.text(.10, .907, f"Equal expected dose per pair  /  {cfg['trials']} photon trials per condition"
             f"  /  threshold = 1/7", color="#405463", fontsize=12)
    ax, dist = axes[0]
    r = np.arange(1, n//2)
    ax.axvspan(cell["optical_cutoff"]/n, .5, color="#f2f3ed")
    for j, color in enumerate(COLORS):
        series = curves[:, j, 1:]
        counts = np.isfinite(series).sum(axis=0)
        means = np.divide(np.nansum(series, axis=0), counts,
                          out=np.full(len(counts), np.nan), where=counts > 0)
        ax.plot(r/n, means, color=color, lw=1.5,
                ls=["-", "--", "-", ":"][j], label=LABELS[j])
    ax.axhline(manifest["threshold"], ls="--", color="#666", lw=.9)
    ax.axvline(cell["stripe_ring"]/n, color="#677", ls=":", lw=.8)
    ax.set(xlim=(0, .5), ylim=(-1.06, 1.06), xlabel="Spatial frequency (cycles/pixel)",
           ylabel="Mean FRC", title="A   Radial correlations")
    ax.text(.50, .93, "Outside target support", transform=ax.transAxes, fontsize=9, color="#536061")
    dist.axhline(manifest["threshold"], color="#666", ls="--", lw=.9)
    for j, color in enumerate(COLORS):
        vals = curves[:, j, cell["stripe_ring"]]
        # Uniform jitter in x only. Each point represents one independent photon trial.
        jitter = np.random.default_rng(j).uniform(-.13, .13, len(vals))
        dist.scatter(j+jitter, vals, s=11, alpha=.42, linewidths=0, color=color)
        finite = vals[np.isfinite(vals)]
        if len(finite):
            dist.plot([j-.20, j+.20], [np.median(finite)]*2, color=color, lw=2.5)
        else:
            dist.text(j, -.1, "No data", ha="center", fontsize=8, color="#536061")
    if not np.isfinite(curves[:, :, 1:]).any():
        ax.text(.04, .52, "No defined FRC", transform=ax.transAxes, color="#536061")
    s, t = cfg["shifts"]
    dist.set(xlim=(-.45, 3.45), xticks=range(4), xticklabels=["Split", "Fixed", f"Shift {s} px", f"Shift {t} px"],
             ylim=(-1.06, 1.06), ylabel="Stripe-ring FRC",
             title=f"B   Ring {cell['stripe_ring']}  |  {n} px · {dose} counts · {amp:.0%} stripe")
    ax.legend(fontsize=8, loc="lower left", ncol=2, bbox_to_anchor=(0, -.47), frameon=False)
    cmap = LinearSegmentedColormap.from_list("ink", ["#eef4f2", "#8cbab2", "#104e56"])
    for panel, method, letter, title in zip(axes[1], ("split", "shift"), "CD",
                                           ["Photon split", f"Shift {s} px, then register"]):
        rows = [(size, dose) for size in cfg["sizes"] for dose in cfg["doses"]]
        amps = cfg["amplitudes"]
        rates = np.full((len(rows), len(amps)), np.nan)
        for e in entries:
            if e["flat"] == "False" and e["method"] == method:
                address = (rows.index((int(e["size"]), float(e["dose"]))), amps.index(float(e["amplitude"])))
                if int(e["valid"]):
                    rates[address] = int(e["hits"])/int(e["valid"])
        panel.imshow(rates, vmin=0, vmax=1, cmap=cmap, aspect="auto")
        for idx, value in np.ndenumerate(rates):
            panel.text(idx[1], idx[0], f"{100*value:.0f}%" if np.isfinite(value) else "n/a",
                       ha="center", va="center", color="white" if value>.63 else "#153b3d")
        panel.set(xticks=range(len(amps)), xticklabels=[f"{a:.0%}" for a in amps],
                  yticks=range(len(rows)), yticklabels=[f"{a} px  /  {b:g}" for a,b in rows],
                  xlabel="Stripe amplitude / mean", ylabel="Width / counts per pixel",
                  title=f"{letter}   {title}  |  fraction above 1/7")
    fig.savefig(args.output, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    main()
