"""Independent order-statistic probabilities and raw-loss intervals, from project cwd."""
import csv
import gzip
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.special import betainc

for folder, field in [('weight','viscera_weight'), ('rings','rings')]:
    groups = defaultdict(list)
    with open('examples/abalone_pairs.csv') as source:
        for row in csv.DictReader(source):
            groups[float(row['whole_weight'])].append(float(row[field]))
    groups = [np.asarray(groups[v]) for v in sorted(groups)]
    target = np.concatenate(groups)
    n = len(target)
    # CDF intervals per proxy tie group. The j-th order statistic of uniform
    # ranks has a beta law. A selected row within a tied group is exchangeable.
    bounds = np.r_[0, np.cumsum([len(g) for g in groups]) / n]
    means, seconds = [np.array([op(g) for g in groups]) for op in
                      [np.mean, lambda g: np.mean(g*g)]]
    var_sum = 0
    for j in range(1,6):
        probs = np.diff(betainc(j,6-j,bounds))
        var_sum += probs@seconds - (probs@means)**2
    eq_ratio = var_sum/(5*np.var(target))
    f = Path('evidence/v3')/folder
    reported = json.loads((f/'summary.json').read_text())
    assert np.isclose(eq_ratio,reported['theoretical_equal_measure'],rtol=1e-11)
    assert np.isclose(eq_ratio*31/25,reported['theoretical_equal_budget'],rtol=1e-11)
    with gzip.open(f/'estimates.csv.gz','rt') as source:
        values = np.array([[float(row[name+'_centered']) for name in ('rss','srs_equal','srs_budget')]
                           for row in csv.DictReader(source)])
    losses = (values - (np.mean(target)-float(Fraction(reported['origin_fraction']))))**2
    for col, ref in [(1,'equal_measure'),(2,'equal_budget')]:
        a,b=losses[:,0],losses[:,col]
        ratio = a.mean()/b.mean()
        se = (a/a.mean()-b/b.mean()).std(ddof=1)/np.sqrt(len(a))
        endpoints=ratio*np.exp(np.array([-1,1])*1.96*se)
        assert np.allclose(endpoints,reported['ratios'][ref]['ci95'],rtol=1e-10)
    min_cycles = next(i for i in range(1,7) if eq_ratio * 31 / (5*i) < 1)
    max_price = (Fraction(625,4)/min_cycles-25)/25
    assert str(max_price)==reported['integer_budget_boundary']['favorable_prices']['max_fraction']
    print(field,n,len(groups),len(losses),round(eq_ratio*31/25,8),round(ratio,8),
          endpoints.round(8).tolist(),str(max_price))
