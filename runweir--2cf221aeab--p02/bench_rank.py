"""Paired microbenchmark of the original full sort and maintained ordered window."""
from collections import deque
from fractions import Fraction
import json
import platform
import random
from statistics import median
from time import perf_counter

from model import LagWindow


def full_sort(samples, size, q):
    window = deque(maxlen=size)
    total = 0
    for value in samples:
        window.append(value)
        index = (len(window)*q.numerator-1)//q.denominator
        total += sorted(window)[index]
    return total


def rolling(samples, size, q):
    window = LagWindow(size, q)
    return sum(window.observe(value) for value in samples)


def benchmark():
    rng = random.Random(123)
    samples = [rng.randrange(4096) for _ in range(10000)]
    report = {"python": platform.python_version(), "samples": len(samples), "runs": []}
    for size in (64, 1024):
        times = {f.__name__: [] for f in (full_sort, rolling)}
        sums = set()
        for repeat in range(4):
            methods = (full_sort, rolling) if repeat % 2 == 0 else (rolling, full_sort)
            for method in methods:
                start = perf_counter()
                sums.add(method(samples, size, Fraction(19, 20)))
                times[method.__name__].append(round(perf_counter()-start, 6))
        assert len(sums) == 1
        report["runs"].append(dict(window=size, seconds=times, checksum=sums.pop(),
                              median_ratio=median(times["full_sort"])/median(times["rolling"])))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    benchmark()
