"""Focused V0 probe with a separate random stream; writes batch evidence to stdout."""
import csv
import math
import sys
from dataclasses import replace

import numpy as np

from asian import Contract, estimate, geometric_price, payoffs


def main():
    c = Contract()
    rows = []
    for rep in range(32):
        rng = np.random.default_rng(np.random.SeedSequence([73021, 0, rep]))
        a,g = payoffs(c, rng.standard_normal((4096,c.fixings)))
        value, beta, _ = estimate(a,g,128,geometric_price(c))
        rows.append(dict(replicate=rep,paths=len(a),min_a_minus_g=float((a-g).min()),
                         mean_a=a.mean(),mean_g=g.mean(),center=geometric_price(c),
                         fitted_beta=beta,controlled=value))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    gs = np.array([r['mean_g'] for r in rows])
    z = (gs.mean()-geometric_price(c)) / (gs.std(ddof=1)/math.sqrt(len(rows)))
    c1 = replace(c,fixings=1)
    a1,g1 = payoffs(c1,np.linspace(-3,3,200)[:,None])
    if min(r['min_a_minus_g'] for r in rows) < -1e-10 or abs(z) > 4 or np.max(np.abs(a1-g1))>1e-10:
        raise SystemExit("probe failed: AM-GM, geometric mean calibration or one-fixing identity")
    print(f"32 batches, 131072 paths; geometric calibration z={z:.3f}; checks pass",file=sys.stderr)


if __name__ == '__main__':
    main()
