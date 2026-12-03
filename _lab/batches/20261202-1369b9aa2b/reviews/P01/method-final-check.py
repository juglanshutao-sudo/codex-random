"""Independent 3x3 Gaussian covariance and paired-trial audit, from project cwd."""
import csv
import json
from collections import defaultdict
from math import isclose, sqrt
from pathlib import Path
from statistics import mean, stdev


def bilinear(x, matrix, y):
    return sum(v * w * matrix[i][j] for i, v in enumerate(x) for j, w in enumerate(y))


bench = json.loads(Path('examples/bench.json').read_text())
summary = json.loads(Path('evidence/reference.json').read_text())
pairs = defaultdict(list)
with open('evidence/reference-trials.csv') as f:
    for row in csv.DictReader(f):
        for ref in 'BC':
            truth, hat, baseline = (float(row[key]) for key in ('truth_A', 'hat_A', 'baseline_A' + ref))
            pairs[row['scenario'], float(row['sigma_B']), ref].append((hat-truth)**2 - (baseline-truth)**2)
n = summary['n']
for scenario in summary['results']:
    loading = bench['scenarios'][scenario['scenario']]
    for cell in scenario['cells']:
        sigma = [bench['sigma'][0], cell['sigma_B'], bench['sigma'][2]]
        covariance = [[loading[i]*loading[j] + (sigma[i]**2 if i == j else 0)
                       for j in range(3)] for i in range(3)]
        ab, ac = (1,-1,0), (1,0,-1)
        u, v, c = [bilinear(x, covariance, y) for x, y in [(ab, ab), (ac, ac), (ab, ac)]]
        target = covariance[0][0]
        baseline = u if cell['reference'] == 'B' else v
        delta = ((u*v + c*c - 2*baseline**2)/(n-1)
                 + (c-target)**2 - (baseline-target)**2)
        vals = pairs[scenario['scenario'], cell['sigma_B'], cell['reference']]
        se = stdev(vals)/sqrt(len(vals))
        for got, expected in [(delta,cell['analytic_delta']), (mean(vals),cell['paired_delta']),
                              (se,cell['paired_se']), (mean(vals)-1.96*se,cell['ci95'][0]),
                              (mean(vals)+1.96*se,cell['ci95'][1])]:
            assert isclose(got,expected,rel_tol=1e-11,abs_tol=1e-11), (got,expected)
        if cell['sigma_B'] == 1.7:
            print(scenario['scenario'], cell['reference'], 'delta', round(delta,8), 'paired se', round(se,8))
print('matrix formula, paired MC intervals and target rows verified',len(pairs),sum(map(len,pairs.values()))//2)
