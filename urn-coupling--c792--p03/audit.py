"""Recompute the saved study from its counts without importing the simulator."""
import argparse
import csv
from fractions import Fraction as F
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

METHODS = ('independent', 'maximal', 'label-cdf', 'payoff-cdf')


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def audit(path):
    manifest = json.loads((path/'manifest.json').read_text())
    summary = json.loads((path/'summary.json').read_text())
    raw = path/'blocks.csv.gz'
    check(hashlib.sha256(raw.read_bytes()).hexdigest() == manifest['raw_sha256'], 'raw_sha256')
    n, reps = manifest['draws'], manifest['replicates']
    cases = {case['name']:case for case in manifest['cases']}
    check(set(cases) == set(summary['cases']), 'case names')
    block_rows = {}
    with gzip.open(raw,'rt',encoding='utf8',newline='') as stream:
        for row in csv.DictReader(stream):
            name, method, b = row['case'], row['method'], int(row['block'])
            key = (name,method,b)
            check(key not in block_rows and name in cases and method in METHODS and 0 <= b < reps, f'block key {key}')
            scores = list(map(F,cases[name]['payoff']))
            k = len(scores)
            counts = list(map(int,row['counts'].split()))
            check(len(counts) == k*k and min(counts) >= 0 and sum(counts) == int(row['draws']) == n, f'counts {key}')
            mean = sum(c*(scores[t//k]-scores[t%k]) for t,c in enumerate(counts))/n
            match = sum(counts[i*k+i] for i in range(k))
            check(F(row['mean'])==mean and int(row['matches'])==match, f'block statistics {key}')
            block_rows[key] = mean, match
    check(len(block_rows)==len(cases)*len(METHODS)*reps,'missing blocks')
    for name,case in cases.items():
        p, q, f = (list(map(F,case[k])) for k in ('p','q','payoff'))
        mean_x, mean_y = sum(a*b for a,b in zip(p,f)), sum(a*b for a,b in zip(q,f))
        target = mean_x-mean_y
        ref = [block_rows[name,'independent',b][0] for b in range(reps)]
        for method in METHODS:
            saved = summary['cases'][name]['methods'][method]
            table = [list(map(F,row)) for row in saved['joint']]
            check([sum(row) for row in table]==p and [sum(col) for col in zip(*table)]==q,'marginals')
            k = len(f)
            check(all(w>=0 for row in table for w in row),'negative cell mass')
            diffs = [(table[i][j],f[i]-f[j]) for i in range(k) for j in range(k)]
            variance = sum(w*d*d for w,d in diffs)-target*target
            agreement = sum(table[i][i] for i in range(k))
            cov = sum(table[i][j]*f[i]*f[j] for i in range(k) for j in range(k))-mean_x*mean_y
            exact = dict(variance=variance,mean=target,covariance=cov,agreement=agreement,
                         theoretical_batch_variance=variance/n)
            for field,value in exact.items():
                check(F(saved[field])==value,f'{name} {method} {field}')
            data = [block_rows[name,method,b] for b in range(reps)]
            means = [x for x,_ in data]
            diff = [(x-target)**2-(y-target)**2 for x,y in zip(means,ref)]
            center = float(statistics.mean(diff))
            se = math.sqrt(float(statistics.variance(diff)/reps))
            observed = dict(observed_mean=statistics.mean(means), observed_batch_variance=statistics.variance(means),
                            observed_agreement=F(sum(a for _,a in data),n*reps), paired_mse_diff=center)
            for field,value in observed.items():
                check(math.isclose(float(value),saved[field],rel_tol=1e-12,abs_tol=1e-15), f'{name} {method} {field}')
            lo,hi = saved['paired_mse_diff_ci95']
            check(math.isclose(lo,center-1.96*se,abs_tol=1e-15) and math.isclose(hi,center+1.96*se,abs_tol=1e-15),
                  f'{name} {method} paired interval')
    return len(block_rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study',type=Path)
    args = parser.parse_args()
    try:
        count = audit(args.study)
        print(f'Verified {count} blocks, their exact moments, and empirical paired summaries.')
    except (OSError, ValueError, KeyError, IndexError, TypeError) as err:
        sys.exit(f'audit failed: {err}')
