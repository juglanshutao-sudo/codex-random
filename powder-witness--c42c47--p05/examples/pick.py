"""Regenerate the example peak list from the unmodified Zenodo scan (SciPy 1.17.0)."""
import csv
import sys
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

scan = Path(__file__).with_name("Calcite.dat")
angles, counts = np.loadtxt(scan).T
indices, _ = find_peaks(counts, distance=6, prominence=45)
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("two_theta", "intensity"))
for i in indices:
    if 15 <= angles[i] <= 70:
        writer.writerow((f"{angles[i]:.2f}", int(counts[i])))
