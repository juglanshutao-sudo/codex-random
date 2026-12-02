"""Draw three preselected panels from the saved study with optional matplotlib."""
import argparse
import csv
import gzip
from pathlib import Path


def render(study, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    choices = [(0.7, "plus", "heatbath"), (0, "plus", "metropolis"),
               (0.7, "alternating", "heatbath")]
    panels = {choice: [] for choice in choices}
    with gzip.open(study/"curves.csv.gz", "rt") as stream:
        for row in csv.DictReader(stream):
            key = (float(row["beta_j"]), row["initial"], row["kernel"])
            if key in panels and int(row["length"]) == 6:
                panels[key].append(row)
    if not all(panels.values()):
        raise ValueError("requires L=6 and the three cases in examples/study.json")
    with (study/"summary.csv").open() as stream:
        eps = float(next(csv.DictReader(stream))["epsilon"])
    fig, axs = plt.subplots(1, 3, figsize=(11.4, 3.55), sharey=True)
    for ax, (b, initial, kernel) in zip(axs, choices):
        rows = panels[b, initial, kernel]
        t = [int(row["step"]) for row in rows]
        for key, name, color, line in (
            ("energy_bias", "Energy bias", "#b24923", "-"),
            ("magnetization_bias", "Signed magnetization bias", "#22627d", "--"),
            ("tv", "Total variation", "#413747", "-.")):
            ax.plot(t, [float(row[key]) for row in rows], label=name, color=color, ls=line, lw=1.7)
        ax.axhline(eps, lw=1, color="#777", ls=":", label=f"Threshold {eps:g}")
        ax.set_title(f"{kernel.capitalize()} · βJ = {b:g}\n{initial} start", loc="left", fontsize=11)
        ax.set_xlabel("Single-site proposals")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#ddd", linewidth=.5)
    axs[0].set_ylabel("Absolute discrepancy")
    fig.suptitle("When does a six-spin ring look equilibrated?", x=.065, ha="left", fontsize=16)
    fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, .10, 1, .99))
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.study, args.output)
