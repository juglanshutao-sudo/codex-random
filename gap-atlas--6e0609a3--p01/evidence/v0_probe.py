"""Small geometry and physical-coordinate feasibility check; no study outcomes."""
from pathlib import Path
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from gap_atlas import fit, gap_geometry, paired_masks

t = np.array([0., .04, .32, .62, .75, 1.])
q = np.array([.20, .42, .78])
pred = fit(t, 1.7*t-.2, q)
records = []
for seed in range(24):
    iid, burst = paired_masks(121, .25, 6, np.random.default_rng(seed))
    records.append([int(iid.sum()), int(burst.sum()),
                    gap_geometry(np.arange(121), iid)[1], gap_geometry(np.arange(121), burst)[1]])
stats = dict(affine_max_abs_error=[float(np.max(abs(val-(1.7*q-.2)))) for val in pred],
             unequal_budgets=sum(r[0] != r[1] for r in records),
             median_max_run_iid=float(np.median([r[2] for r in records])),
             median_max_run_burst=float(np.median([r[3] for r in records])),
             columns=['iid_count','burst_count','iid_longest_run','burst_longest_run'], seeds_0_to_23=records)
assert max(stats['affine_max_abs_error']) < 1e-12
assert stats['unequal_budgets'] == 0 and stats['median_max_run_burst'] > stats['median_max_run_iid']
print(json.dumps(stats, indent=2))
