"""Optional figure builder. Reads the published counts; requires Matplotlib."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path(__file__).parent / "evidence")
    out = parser.parse_args().evidence
    with (out / "sensitivity.csv").open(encoding="utf-8") as f:
        rows = {(int(r["speed"]), int(r["error"])): r for r in csv.DictReader(f) if r["layout"] == "ends"}
    speeds = sorted({v for v, _ in rows})
    errors = sorted({e for _, e in rows})
    fig, axes = plt.subplots(1, 3, figsize=(11.1, 4.6))
    fields = [("rejected", "Records rejected", "Purples", 24),
              ("truth_tuple_feasible", "True sequence feasible", "BuGn", 24),
              ("wrong_singleton_records", "Records with a wrong singleton", "Oranges", 2)]
    for ax, (field, name, cmap, vmax) in zip(axes, fields):
        array = [[int(rows[v, e][field]) for e in errors] for v in speeds]
        ax.imshow(array, cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
        for i, values in enumerate(array):
            for j, value in enumerate(values):
                ax.text(j, i, str(value), ha="center", va="center", fontsize=9,
                        color="white" if value > vmax * .62 else "#202027")
        ax.add_patch(Rectangle((errors.index(2)-.47, speeds.index(8)-.47), .94, .94,
                               edgecolor="#265cc0", linewidth=2, facecolor="none"))
        ax.set_xticks(range(len(errors)), labels=errors)
        ax.set_yticks(range(len(speeds)), labels=speeds)
        ax.set_title(name, loc="left", fontsize=11, fontweight="bold", pad=9)
        ax.set_xlabel("Declared error bound")
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].set_ylabel("Declared speed bound")
    fig.suptitle("Rotary encoder calibration on 24 fixed records", x=.055, y=.985,
                 ha="left", fontsize=16, fontweight="bold")
    fig.subplots_adjust(left=.07, right=.985, bottom=.18, top=.81, wspace=.21)
    fig.text(.055, .04, "Counts out of 24 per cell. Blue box marks the generator bounds (8, 2). "
             "The three panels have independent color scales.", fontsize=9)
    fig.savefig(out / "calibration.png", dpi=150, metadata={"Software": "Anchored Phase Lifts"})
    plt.close(fig)


if __name__ == "__main__":
    main()
