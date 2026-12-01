"""Pass extracted P03 source directory as argv[1]. Requires SciPy/Numpy."""
import csv
import hashlib
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

sys.path.insert(0, sys.argv[1])
from sieve import estimate


def generate(seed, ppm, scenario, seconds):
    # Independently regenerate from the specified parameters and random stream.
    n = 600
    rng = random.Random(seed)
    base = 1_700_000_000 * 10**9
    busy = rng.random() < 0.15 / (0.15 + 0.20)
    data = []
    for i in range(n):
        t = seconds * 10**9 * i // (n-1)
        busy = rng.random() < (0.8 if busy else 0.15)
        low = -math.log1p(-rng.random()) * 90_000
        noise = -math.log1p(-rng.random())
        phase = {'rising': i/599, 'falling': 1-i/599, 'steady': .5, 'floor': .5}[scenario]
        drift = t//20_000 if scenario == 'floor' else 0
        d = 5_000_000 + drift + int(low + int(busy) * (1+45*phase)*1e6*noise)
        rx = 31 * 10**9 + (t+d) + ((t+d)*ppm)//10**6
        data.append((base+t, base+rx))
    return data


def audit():
    diffs = defaultdict(list)
    hashes, stress = 0, []
    with (Path(sys.argv[1])/'evidence/study/runs.csv').open() as f:
        for row in csv.DictReader(f):
            scenario = row['scenario']
            seed, truth, sec = map(int, (row['seed'], row['truth_ppm'], row['span_s']))
            pairs = generate(seed, truth, scenario, sec)
            body = 'send_ns,recv_ns\n' + ''.join(f'{x},{y}\n' for x,y in pairs)
            hashes += hashlib.sha256(body.encode('ascii')).hexdigest() == row['sha256']
            s0,r0 = pairs[0]
            x = np.array([(s-s0)/1e9 for s,r in pairs])
            y = np.array([((r-r0)-(s-s0))/1e3 for s,r in pairs])
            A = np.column_stack([x, np.ones(len(x))])
            fit = linprog([-x.mean(), -1], A_ub=A, b_ub=y, bounds=[(None,None)]*2, method='highs')
            assert fit.success
            slope, offset = np.linalg.lstsq(A, y, rcond=None)[0]
            diffs['lp'].append(abs(fit.x[0]-float(row['lp'])))
            diffs['ols'].append(abs(slope-float(row['ols'])))
            blocks = [arr[np.argsort((y-slope*x)[arr], kind='stable')[4]] for arr in np.array_split(np.arange(len(x)),12)]
            slopes = [(y[b]-y[a])/(x[b]-x[a]) for j,b in enumerate(blocks) for a in blocks[:j]]
            diffs['anchor'].append(abs(np.median(slopes)-float(row['anchor'])))
            if (scenario, truth, sec) == ('rising', 0, 600):
                errs = []
                for idx in (0, 599):
                    altered = list(pairs)
                    # Synthetic timestamp anomaly, force one observed delay to 1ms
                    # (clock transform is identity at 0 ppm), 4 ms beneath floor.
                    s,r = altered[idx]
                    altered[idx] = (s,s+31*10**9+1_000_000)
                    result = estimate(altered)
                    errs.append([abs(result[k]) for k in ('lp_ppm', 'anchor_ppm')])
                stress.append(errs)
    print(f'{hashes}/480 regenerated exact input digests')
    print({k:float(max(v)) for k,v in diffs.items()})
    print('outlier stress [first/last] x [lp,anchor] median absolute ppm', np.median(stress,axis=0).tolist())


if __name__ == '__main__':
    audit()
