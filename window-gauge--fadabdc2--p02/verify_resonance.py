"""Reconstruct every V3 raw observation and loss directly from public inputs."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from functools import lru_cache
from math import ceil, gcd, isclose
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parent


def audit(folder):
    with (folder/'origins.csv').open() as f:
        origins = {(int(r['seed']), int(r['period'])):int(r['origin']) for r in csv.DictReader(f)}
    with (folder/'reset_schedule.csv').open() as f:
        shifts = {(int(r['seed']),int(r['block'])):int(r['shift']) for r in csv.DictReader(f)}
    assert len(origins) == 80 and len(shifts) == 2048
    assert all(shifts[s,0] == 0 for s in range(100,108))

    @lru_cache(maxsize=1500)
    def population(period, origin, end, width):
        counts = Counter((t+origin) % period for t in range(end-width, end))
        ranks = {}
        cumulative = 0
        for level in sorted(counts):
            ranks[level] = (cumulative+1, cumulative+counts[level])
            cumulative += counts[level]
        return ranks

    @lru_cache(maxsize=1)
    def observations(seed, period, phase, policy, end, width):
        first = end-width
        selected = []
        for b in range(first//16, (end-1)//16+1):
            shift = shifts[seed, b] if policy == 'reset' else 0
            timestamp = 16*b + (phase+shift)%16
            if first <= timestamp < end:
                selected.append((timestamp+origins[seed,period])%period)
        return sorted(selected)

    seen = set()
    residuals = defaultdict(list)
    with gzip.open(folder/'queries.csv.gz', 'rt') as f:
        for r in csv.DictReader(f):
            seed, period, origin, phase, end, width, q = (int(r[k]) for k in
                ('seed','period','origin','initial_phase','end','width','percent'))
            policy = r['policy']
            assert seed in range(100,108) and period in (15,16,17,30,31,32,33,34,48,64)
            assert end in (2048,2303,2816,3331,4096) and width in (193,769,2048)
            assert q in (50,90,99) and policy in ('fixed','reset') and 0 <= phase < 16
            key = (seed,period,phase,policy,end,width,q)
            assert key not in seen
            seen.add(key)
            assert origin == origins[seed,period]
            ranks = population(period,origin,end,width)
            selected = observations(seed,period,phase,policy,end,width)
            assert len(selected) == int(r['active'])
            assert len(set(selected)) == int(r['distinct'])
            if policy == 'fixed' and width == 2048:
                assert int(r['distinct']) == period // gcd(period,16)
            exact_rank = ceil(width*q/100)
            exact = next(x for x,(lo,hi) in ranks.items() if lo <= exact_rank <= hi)
            estimate = selected[ceil(len(selected)*q/100)-1]
            assert (exact, estimate) == (int(r['exact']),int(r['estimate']))
            lo, hi = ranks[estimate]
            loss = abs(min(max(exact_rank, lo),hi) - exact_rank) / width
            assert isclose(loss,float(r['rank_error']),abs_tol=1e-15)
            residuals[seed,period,policy].append(loss)
    assert len(seen) == 115200
    summary = json.loads((folder/'summary.json').read_text())
    def difference(seed,p):
        return fmean(residuals[seed,p,'fixed']) - fmean(residuals[seed,p,'reset'])
    paired = [fmean(difference(seed,p) for p in (32,48,64))
              - fmean(difference(seed,p) for p in (15,17,31,33)) for seed in range(100,108)]
    assert isclose(fmean(paired),summary['contrast'],rel_tol=1e-12)
    print(f'V3 audited {len(seen)} query rows, all timestamps and orbit sizes, contrast {fmean(paired):.8f}.')


if __name__ == '__main__':
    audit(ROOT/'evidence'/'resonance')
