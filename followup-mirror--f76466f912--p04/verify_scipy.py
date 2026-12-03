"""Optional external cross-check. Run with SciPy >=1.11."""
from pathlib import Path
from collections import Counter
import random

import scipy
from scipy.stats import CensoredData, ecdf
from mirror import read_observations, steps


def compare(observations):
    t = [x for x, _ in observations]
    e = [kind == "E" for _, kind in observations]
    for field, split in (("corrected", True), ("flipped", False)):
        # For estimating C, an original E is a right-censoring observation
        # removed immediately before the reported C events at that clock tick.
        times = [2*x + int(split and not original_e) for x, original_e in zip(t, e)]
        model = ecdf(CensoredData.right_censored(times, e)).sf
        for row in steps(Counter(observations)):
            value = model.evaluate(2*row.time+1)
            assert abs(float(getattr(row, field)) - value) < 1e-12, (row, field, value)


for name in ("mixed", "prodlim"):
    compare(read_observations(Path(__file__).parent / "examples" / (name + ".csv")))
rng = random.Random(8129)
for _ in range(100):
    compare([(rng.randrange(0, 8), rng.choice("EC")) for _ in range(31)])
print(f"SciPy {scipy.__version__} ecdf: 2 fixtures + 100 seeded cohorts, both curves agree within 1e-12.")
