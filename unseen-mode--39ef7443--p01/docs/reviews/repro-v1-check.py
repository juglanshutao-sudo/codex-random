"""Audit regional estimates from a second data stream. Run from project root."""
from pathlib import Path
import csv
import gzip
import sys

import numpy as np
from scipy.stats import norm

for name in sys.argv[1:]:
    folder = Path(name)
    with (folder/'cells.csv').open() as f:
        cfg = next(csv.DictReader(f))
    d, p, q = (float(cfg[k]) for k in ('d', 'p', 'q'))
    n = int(cfg['n'])
    truth = (1-p)*norm.sf(d/2) + p*norm.sf(-d/2)
    with gzip.open(folder/'trials.csv.gz', 'rt') as data:
        rows = list(csv.DictReader(data))
    for arm in ('base', 'defense', 'direct'):
        group = [r for r in rows if r['arm']==arm]
        err = np.array([abs(float(r['raw_region'])-truth) for r in group])
        missed = np.array([int(r['latent'])==0 for r in group])
        passes = np.array([r['status']=='pass' for r in group])
        print(folder.name, arm, 'n/nohit/bad/bad-and-nohit/silent',
              len(group), sum(missed), sum(err>.075), sum(missed & (err>.075)), sum(passes & (err>.075)))
    # Independent mixture using ordinary Gaussian densities, direct weights and its own RNG.
    rng = np.random.default_rng(331820)
    vals = []
    for _ in range(400):
        label = rng.random(n)<q
        x = np.where(label, rng.normal(d,1,n), rng.normal(.15,1.05,n))
        f = (1-p)*norm.pdf(x)+p*norm.pdf(x,d)
        g = (1-q)*norm.pdf(x,.15,1.05)+q*norm.pdf(x,d)
        w = f/g
        vals.append((label.sum()==0, abs(np.average(x>d/2, weights=w)-truth)>.075))
    nohit, bad = np.array(vals).T
    print(folder.name,'independent n/nohit/bad/bad-and-nohit',len(vals),sum(nohit),sum(bad),sum(nohit&bad))
