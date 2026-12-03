"""Summarize within-trial full-minus-early differences from bench_pruning.py CSV."""
import csv
import statistics
import sys
from collections import defaultdict


def summarize(source):
    groups = defaultdict(dict)
    for row in csv.DictReader(source):
        key = row["case"], row["orientation"]
        unit = int(row["trial"]), int(row["early_stop"])
        if unit in groups[key]:
            raise ValueError(f"重复试验 {key} {unit}")
        groups[key][unit] = row
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("case", "orientation", "pairs", "early_cells", "full_cells", "cells_saved_pct",
                     "median_full_minus_early_ms", "min_delta_ms", "max_delta_ms", "early_faster_trials"))
    for (name, direction), block in groups.items():
        trials = sorted({trial for trial, _ in block})
        deltas = []
        for trial in trials:
            early, full = block[trial, 1], block[trial, 0]
            for field in ("reachable", "first_dead_row", "threshold_sq", "rows", "columns"):
                assert early[field] == full[field]
            deltas.append((int(full["cpu_ns"]) - int(early["cpu_ns"])) / 1e6)
        early_cells, full_cells = int(early["cells"]), int(full["cells"])
        writer.writerow((name, direction, len(trials), early_cells, full_cells,
                         round(100 * (1 - early_cells / full_cells), 3),
                         round(statistics.median(deltas), 4), round(min(deltas), 4),
                         round(max(deltas), 4), sum(delta > 0 for delta in deltas)))


if __name__ == "__main__":
    summarize(sys.stdin)
