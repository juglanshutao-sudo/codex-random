"""Feasibility probe: preserve both closed metadata endpoints on a discrete clock."""
from fractions import Fraction as F
from math import ceil, floor
from pathlib import Path
from pymseed import MS3Record


def buckets(n, rate, epochs):
    events = {0, n}
    windows = []
    for start, end in epochs:
        lo = max(0, ceil(start * rate))
        hi = min(n, floor(end * rate) + 1)
        if lo < hi:
            events.update((lo, hi))
            windows.append((lo, hi))
    cuts = sorted(events)
    return [(a, b, sum(lo <= a < hi for lo, hi in windows))
            for a, b in zip(cuts, cuts[1:])]


if __name__ == '__main__':
    for name, hz, split, expected in [
        ('off_grid', F(10), F('2.35'), [(0,24,1),(24,100,1)]),
        ('on_grid', F(10), F('2.3'), [(0,23,1),(23,24,2),(24,100,1)]),
        ('thirds', F(20,3), F('0.45'), [(0,3,1),(3,4,2),(4,100,1)])]:
        actual = buckets(100, hz, [(0,split),(split,20)])
        assert actual == expected and sum(b-a for a,b,_ in actual) == 100
        print(name, actual)
    for path in sorted((Path(__file__).resolve().parents[1]/'fixtures').glob('*.mseed')):
        with MS3Record.from_file(path, unpack_data=True) as stream:
            records = [(r.samplecnt, r.samprate) for r in stream]
        print(path.name, 'decoded records', records)
