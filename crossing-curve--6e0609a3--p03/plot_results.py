"""Optional figure generator. Install matplotlib, then run with a summary JSON and output PNG."""
import argparse
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("summary")
    cli.add_argument("output")
    args = cli.parse_args()
    with open(args.summary, encoding="utf-8") as source:
        result = json.load(source)
    p = result["probabilities"]
    fig, (line, grid) = plt.subplots(1, 2, figsize=(9.5, 4.1), constrained_layout=True)
    for label, color, offset in (("permutation", "#126c66", -.002), ("bfs", "#b35828", .002)):
        stats = result["statistics"][label]
        line.errorbar([x+offset for x in p], stats["mean"], yerr=stats["pooled_standard_error"],
                      label=label.upper() if label == "bfs" else "Permutation",
                      marker="o", markersize=3.5, linewidth=1.4, capsize=3, color=color)
    line.set(xlabel="Occupation probability p", ylabel="Top-to-bottom crossing probability",
             title="Finite crossing curve (mean ± 1 SE)", ylim=(-.035,1.035))
    line.legend(frameon=False)
    line.spines[["top", "right"]].set_visible(False)
    cov = result["statistics"]["permutation"]["batch_covariance"]
    corr = [[v / math.sqrt(cov[i][i]*cov[j][j]) if cov[i][i]*cov[j][j] > 0 else math.nan
             for j, v in enumerate(row)] for i, row in enumerate(cov)]
    im = grid.imshow(corr, vmin=-1, vmax=1, cmap="BrBG", origin="lower")
    grid.set(xticks=range(len(p)), yticks=range(len(p)), xticklabels=p, yticklabels=p,
             xlabel="Occupation probability p", ylabel="Occupation probability q",
             title="Permutation batch correlation")
    fig.colorbar(im, ax=grid, shrink=.85)
    cfg = result["config"]
    fig.suptitle(f"Open {cfg['side']} × {cfg['side']} lattice   |   {cfg['batches']} batches × "
                 f"{cfg['budget']} lattices per method", fontsize=12, fontweight="bold")
    fig.savefig(args.output, dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    main()
