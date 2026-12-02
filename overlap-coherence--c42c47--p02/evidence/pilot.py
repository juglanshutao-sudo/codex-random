"""Independent V0 feasibility run; execute from project directory."""
import csv
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spectral import Setup, records, coherence, segment_fft
s = Setup()
rng = np.random.default_rng(9433)
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["trial", "msc", "reject_K", "reject_effective"])
_, a, b = s.thresholds()
for block in range(8):
    pair = records(rng, 128, s.n, 0, 0)
    values = coherence(segment_fft(pair, s))[..., s.bin]
    for j, m in enumerate(values):
        writer.writerow([block*128+j, m, int(m>a), int(m>b)])
