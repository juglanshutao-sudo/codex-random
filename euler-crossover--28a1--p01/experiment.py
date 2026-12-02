"""Execute the registered budget grid, producing a long-form CSV."""
import csv
import json
import sys
from pathlib import Path
from crossover import F, METHODS, analyse

grid = json.loads(Path(__file__).with_name("conditions.json").read_text())
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("family", "q", "N", "method", "terms", "differences", "binary64",
                 "trunc", "rounding", "total", "trunc_ratio", "binary_ratio", "binary_winner"))
for family in grid["family"]:
    for q in grid["q"]:
        report = analyse(F(q), family, max(grid["budget"]))
        for k in grid["budget"]:
            row = report["rows"][k-1]
            for m in METHODS:
                d = row[m]
                writer.writerow((family, q, k, m, k, row[m + "_differences"], d["binary64"],
                                 d["trunc"], d["rounding"], d["total"], row["trunc_ratio"],
                                 row["binary_ratio"], row["binary_winner"]))
