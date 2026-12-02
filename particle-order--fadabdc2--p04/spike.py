"""Enumerate both possible systematic selections of the N=16 fixture."""
import csv
import sys

import numpy as np
from resampling import ancestor_indices

n = 16
x = np.tile([19., 23.], n // 2)
w = np.tile([0.5, 1.5], n // 2) / n
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["order", "offset", "temperature_C", "ancestor_indices"])
for name, order in [("alternating", np.arange(n)), ("sorted", np.argsort(x, kind="stable"))]:
    for offset in (0.25, 0.75):
        ancestors = ancestor_indices(w[order], np.full(n, offset), "systematic")
        writer.writerow([name, offset, x[order][ancestors].mean(), " ".join(map(str, ancestors))])
