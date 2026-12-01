"""Cross-check the interval certificate with 8 additional grid steps per interval."""
import csv
import sys
from pathlib import Path

import numpy as np

from chord import adaptive, bernstein, corpus, diameter, score, uniform

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidence/enclosure")
examples = dict(corpus())
mesh = np.linspace(0, 1, 16385)
with (root/"bounds.csv").open() as file:
    count = 0
    for row in csv.DictReader(file):
        p = examples[row["curve"]]
        k = int(row["segments"])
        method = {"adaptive": adaptive, "uniform": uniform}[row["method"]]
        points = method(p, k)[1]
        value, _ = score(points, bernstein(p, mesh), mesh, diameter(p))
        assert float(row["lower"])-1e-13 <= value <= float(row["upper"])+1e-13, row
        count += 1
assert count == 690
print(f"{count} intervals of worst geometric error contain each 16,385-point score (absolute allowance 1e-13).")
