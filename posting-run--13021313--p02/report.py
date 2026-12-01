"""Summarize all observed sign transitions, including unexpected reversals."""
import argparse
import csv
from collections import defaultdict
from statistics import median
from pathlib import Path


def summarize(path):
    with path.open(newline="", encoding="utf-8") as f:
        cells = list(csv.DictReader(f))
    summaries = {}
    for layout in ("original", "permuted"):
        for width in (256, 1024, 4096):
            groups = defaultdict(dict)
            for c in cells:
                if c["layout"] == layout and int(c["page_ids"]) == width:
                    groups[(int(c["seed"]), int(c["cluster_eighths"]))][c["codec"]] = c
            observations = {}
            for seed in sorted(set(s for s, _ in groups)):
                signs = []
                for k in range(9):
                    pair = groups[seed, k]
                    diff = int(pair["fill"]["total_bytes"]) - int(pair["gap"]["total_bytes"])
                    signs.append("+" if diff > 0 else "-" if diff < 0 else "0")
                observations[seed] = "".join(signs)
            summaries[layout, width] = observations
            print(layout, width, " ".join(f"{s}={row}" for s, row in observations.items()))
    print("\n+ means gap smaller, - means fill smaller, 0 means equal.")
    result = summaries["original", 1024]
    supported = all(s.startswith("+") and s.endswith("-") for s in result.values())
    print(f"Primary endpoint reversal on each seed: {supported}")
    print("cell rows", len(cells), "verified short queries", sum(int(c["queries_checked"]) for c in cells))
    print("\nPrimary medians across seeds, serialized bytes / uniform p95 / anchored p95")
    for k in range(9):
        line = []
        for codec in ("gap", "fill", "raw"):
            subset = [c for c in cells if c["layout"] == "original" and int(c["page_ids"]) == 1024
                      and c["codec"] == codec and int(c["cluster_eighths"]) == k]
            values = [median(int(c[key]) for c in subset) for key in
                      ("total_bytes", "uniform_p95", "anchored_p95")]
            line.append(f"{codec}=" + "/".join(str(v) for v in values))
        print(k, *line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=Path("evidence/cells.csv"))
    summarize(parser.parse_args().csv)
