"""Reproduce the prespecified finite games, independent baselines and times."""
import argparse
import csv
import itertools
import json
import platform
import statistics
import sys
import time

from chamber import analyze
from swing import sweep_rows
from test_chamber import brute, voters


def census():
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['weights', 'quota', 'positive_dummies', 'dummy_positions_1based', 'oracle_match'])
    for weights in itertools.combinations_with_replacement(range(1, 5), 5):
        for q in range(1, sum(weights) + 1):
            members = analyze(voters(weights), q)['members']
            swings, pivots, _ = brute(weights, q)
            if swings != [r['swings'] for r in members] or pivots != [r['pivotal_orders'] for r in members]:
                raise AssertionError((weights, q))
            dummy = [str(i) for i, r in enumerate(members, start=1) if r['dummy']]
            out.writerow((' '.join(map(str, weights)), q, len(dummy), ' '.join(dummy), True))


def timed(call):
    samples = []
    for _ in range(3):
        start = time.perf_counter()
        value = call()
        samples.append(time.perf_counter() - start)
    return dict(seconds=samples, median_seconds=statistics.median(samples)), value


def scaling():
    record = dict(python=platform.python_version(), system=platform.system(), machine=platform.machine(),
                  timer='time.perf_counter', single_quota=[])
    for n in (8, 16, 24, 32):
        weights = [1+i%7 for i in range(n)]
        members = voters(weights)
        quota = sum(weights)//2+1
        times, report = timed(lambda: analyze(members, quota))
        case = dict(n=n, weights=weights, quota=quota, dp=times, total_swings=report['total_swings'])
        if n == 8:
            case['enumeration'], (s, p, _) = timed(lambda: brute(weights, quota))
            assert [r['swings'] for r in report['members']] == s
            assert [r['pivotal_orders'] for r in report['members']] == p
        record['single_quota'].append(case)
    members = voters(range(1, 13))
    times, rows = timed(lambda: list(sweep_rows(members, 1, 78)))
    record['full_sweep'] = dict(weights=list(range(1,13)), first=1, last=78, rows=len(rows), **times)
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('method', choices=('census', 'scaling'))
    (census if parser.parse_args().method == 'census' else scaling)()
