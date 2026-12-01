"""Recompute the saved study from its counts without importing the simulator."""
import argparse
from bisect import bisect_right
from itertools import accumulate
import random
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


def verify_input_and_tables(case, saved_case):
    """Derive all four tables directly from interval intersections and marginals."""
    check(case == saved_case['input'], 'manifest and summary inputs disagree')
    labels = case['labels']
    check(labels and all(isinstance(x,str) and x.strip() for x in labels)
          and len(set(labels)) == len(labels), 'invalid labels')
    p, q, scores = (list(map(F, case[k])) for k in ('p','q','payoff'))
    k = len(labels)
    check(len(p) == len(q) == len(scores) == k and min(p+q) >= 0
          and sum(p) == sum(q) == 1, 'invalid marginal distributions')
    check(set(saved_case['methods']) == set(METHODS), 'method names')
    common = [min(x, y) for x,y in zip(p,q)]
    residual = 1 - sum(common)
    tables = {}
    for name in METHODS:
        saved = saved_case['methods'][name]
        table = [list(map(F,row)) for row in saved['joint']]
        check(len(table)==k and all(len(row)==k for row in table), 'joint shape')
        order = sorted(range(k), key=scores.__getitem__) if name=='payoff-cdf' else range(k)
        starts_p, starts_q = {}, {}
        left = right = F(0)
        for i in order:
            starts_p[i], starts_q[i] = left, right
            left += p[i]
            right += q[i]
        for i in range(k):
            for j in range(k):
                if name=='independent':
                    expected = p[i]*q[j]
                elif name=='maximal':
                    expected = common[i] if i==j else F(0)
                    if residual:
                        expected += (p[i]-common[i])*(q[j]-common[j])/residual
                else:
                    lo = max(starts_p[i], starts_q[j])
                    hi = min(starts_p[i]+p[i], starts_q[j]+q[j])
                    expected = max(0, hi-lo)
                check(table[i][j] == expected, f'{case["name"]} {name} coupling cell {i},{j}')
        tables[name] = [v for row in table for v in row]
    denom = math.lcm(*(v.denominator for cells in tables.values() for v in cells))
    limits = {method:list(accumulate(int(v*denom) for v in cells)) for method,cells in tables.items()}
    return tables, denom, limits


def registered_inputs():
    rows = json.loads((Path(__file__).parent/'examples/fixtures.json').read_text())
    for row in rows:
        for key in ('p','q'):
            total = sum(row[key])
            row[key] = [str(F(w,total)) for w in row[key]]
        row['payoff'] = list(map(str,row['payoff']))
    return rows


def verify_decisions(summary, registered):
    methods = {key:case['methods'] for key,case in summary['cases'].items()}
    flags = {}
    if registered:
        def var(case, method):
            return F(methods[case][method]['variance'])
        high, middle = 'high-overlap','middle-common'
        middle_case = summary['cases'][middle]['input']
        max_agreement = sum(min(F(x), F(y)) for x,y in zip(middle_case['p'], middle_case['q']))
        flags = {
            'H1': var(high,'maximal') <= var(high,'independent') / 4,
            'H2': (var(middle,'maximal') >= F(3,2)*var(middle,'independent')
                   and F(methods[middle]['maximal']['agreement'])==max_agreement),
            'H3': all(var(c,'payoff-cdf') <= var(c,m) for c in methods for m in METHODS),
        }
    published = summary['hypotheses']
    check(isinstance(published, dict) and set(published) == set(flags)
          and all(published[k] is flag for k,flag in flags.items()), 'hypotheses inconsistent with exact results')


def audit(path, require_registered=False):
    manifest = json.loads((path/'manifest.json').read_text())
    summary = json.loads((path/'summary.json').read_text())
    raw = path/'blocks.csv.gz'
    check(hashlib.sha256(raw.read_bytes()).hexdigest() == manifest['raw_sha256'], 'raw_sha256')
    n, reps = manifest['draws'], manifest['replicates']
    registered = manifest['registered_fixtures']
    check(type(registered) is bool and manifest['schema']==1, 'manifest schema')
    check(type(n) is int and n>0 and type(reps) is int and reps>=2 and type(manifest['seed']) is int,
          'invalid draws, replicates or seed')
    if registered:
        check(manifest['cases'] == registered_inputs(), 'registered inputs differ from fixtures')
    if require_registered:
        check(registered and (n,reps,manifest['seed']) == (128,512,20261201), 'registered design mismatch')
    cases = {case['name']:case for case in manifest['cases']}
    check(bool(cases) and len(cases)==len(manifest['cases']), 'missing or duplicate case')
    check(set(cases) == set(summary['cases']), 'case names')
    plans = {name:verify_input_and_tables(c,summary['cases'][name]) for name,c in cases.items()}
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
            tables, denominator, limits = plans[name]
            check(all(nobs==0 or mass>0 for nobs,mass in zip(counts,tables[method])), f'zero-probability cell {key}')
            seed_key = json.dumps([manifest['seed'],name,b], ensure_ascii=False, separators=(',',':')).encode()
            rng = random.Random(int.from_bytes(hashlib.sha256(seed_key).digest(), 'big'))
            replay = [0]*len(counts)
            for _ in range(n):
                replay[bisect_right(limits[method], rng.randrange(denominator))] += 1
            check(counts==replay, f'seed replay mismatch {key}')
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
    verify_decisions(summary, registered)
    return len(block_rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study',type=Path)
    parser.add_argument('--require-registered',action='store_true',help='require the frozen fixtures, seed and sample sizes')
    args = parser.parse_args()
    try:
        count = audit(args.study, args.require_registered)
        print(f'Verified {count} blocks, seed replay, joint tables, exact moments, paired summaries and hypothesis flags.')
    except (OSError, ValueError, KeyError, IndexError, TypeError) as err:
        sys.exit(f'audit failed: {err}')
