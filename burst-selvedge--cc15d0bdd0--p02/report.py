"""Summarize the checked-in experiment or any matching scan directory."""
import argparse
import csv
import json
from pathlib import Path


def read_run(path):
    with (path / "counts.csv").open() as source:
        rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(source)]
    with (path / "starts.csv").open() as source:
        maps = {(int(r["depth"]), int(r["width"])): r["outcomes_in_start_order"]
                for r in csv.DictReader(source)}
    manifest = json.loads((path / "run.json").read_text())
    return manifest, rows, maps


def summarize(manifest, rows, maps):
    depths = sorted(manifest["depths"])
    lookup = {(r["depth"], r["width"]): r for r in rows}
    bits = 8 * len(manifest["payload"])
    print(f"Frame: {bits} wire bits. Enumerated trials: {sum(r['starts'] for r in rows)}")
    print("Depth  Guaranteed prefix   First failure (width, start)")
    for depth in depths:
        first = next((w for w in range(1, bits+1)
                      if lookup[depth, w]["starts"] != lookup[depth, w]["recovered"]), None)
        start = next(i for i, x in enumerate(maps[depth, first]) if x != "G") if first else None
        print(f"{depth:5}  {(first-1 if first else bits):17}   {(first, start)}")
    print("\nDepth pair   First width with increased bad delivery   Bad / valid starts   Paired witness")
    for small in depths:
        large = 2 * small
        if large not in depths:
            continue
        for w in range(1, bits+1):
            a, b = lookup[small, w], lookup[large, w]
            if b["accepted_bad"] <= a["accepted_bad"]:
                continue
            before, after = maps[small, w], maps[large, w]
            i = next(i for i, (x, y) in enumerate(zip(before, after))
                     if x in "GR" and y in "MSX")
            print(f"{small:2} -> {large:<2}     {w:4}    "
                  f"{a['accepted_bad']}/{a['starts']} -> {b['accepted_bad']}/{b['starts']}    "
                  f"start={i} {before[i]}->{after[i]}")
            break
        else:
            print(f"{small:2} -> {large:<2}     none")


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    depths = sorted({row["depth"] for row in rows})
    bits = max(r["width"] for r in rows)
    fig, axes = plt.subplots(2, 1, figsize=(9, 6), layout="constrained")
    for ax, limit in zip(axes, (bits, min(32, bits))):
        for d in depths:
            entries = [r for r in rows if r["depth"] == d and r["width"] <= limit]
            ax.plot([r["width"] for r in entries], [r["accepted_bad"]/r["starts"] for r in entries],
                    lw=1.5, label=f"D={d}", marker="." if limit <= 32 else None)
        ax.set_xlim(1, limit)
        ax.set_ylim(-0.02, 1.03)
        ax.set_ylabel("Bad deliveries / all starts")
        ax.set_xlabel("Solid burst width (bits)")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.22)
    axes[0].set_title(f"Full {bits}-bit frame", loc="left", fontweight="bold")
    axes[0].legend(ncol=min(5, len(depths)), fontsize=8, loc="upper left", framealpha=0.92)
    axes[1].set_title(f"Short bursts, widths 1–{min(32,bits)}", loc="left", fontweight="bold")
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--plot", type=Path, help="optional PNG path; needs matplotlib")
    args = parser.parse_args()
    meta, rows, starts = read_run(args.directory)
    summarize(meta, rows, starts)
    if args.plot:
        plot(rows, args.plot)
