"""Single-process, fixed-input measurements. Each timed run starts with an empty cache."""
import gc
import itertools
import json
import os
import platform
import statistics
from time import perf_counter_ns

from counter import count
from replay import check
from validate import make


def queens(n):
    cells = list(itertools.product(range(n), repeat=2))
    ident = lambda row, col: row*n+col+1
    clauses = [tuple(ident(r, c) for c in range(n)) for r in range(n)]
    for (r,c), (s,d) in itertools.combinations(cells, 2):
        if r == s or c == d or abs(r-s) == abs(c-d):
            clauses.append((-ident(r,c), -ident(s,d)))
    return make(n*n, clauses)


def measure(instance, expected, decompose=True, cache=True, repeats=5):
    options = dict(decompose=decompose, cache=cache)
    durations = []
    for i in range(repeats+1):
        gc.collect()
        start = perf_counter_ns()
        report = count(instance, **options)
        elapsed = (perf_counter_ns()-start)/1e6
        assert report["models"] == str(expected)
        if i:
            durations.append(round(elapsed, 3))
    replay = check(instance, report)
    return dict(options=options, count=report["models"], nodes=replay["verified_nodes"],
                stats=report["stats"], samples_ms=durations,
                median_ms=round(statistics.median(durations),3))


def main():
    workloads = []
    for label, rows, expected in [
        ("ten disjoint binary ORs", [(i,i+1) for i in range(1,21,2)], 3**10),
        ("20-site line, no adjacent selections", [(-i,-i-1) for i in range(1,20)], 17711)]:
        instance = make(20, rows)
        workloads.append(dict(name=label, variables=20, clauses=len(rows), input_sha256=instance.sha256,
                              runs=[measure(instance, expected, d, c)
                                    for d, c in itertools.product((True,False), repeat=2)]))
    # A connected constraint family with reference cardinalities (OEIS A000170).
    for n, expected in [(5,10), (6,4), (7,40), (8,92)]:
        instance = queens(n)
        workloads.append(dict(name=f"{n} queens", variables=instance.variables,
                              clauses=len(instance.rows), input_sha256=instance.sha256,
                              runs=[measure(instance, expected, repeats=2)]))
    print(json.dumps(dict(python=platform.python_version(),platform=platform.platform(),
                          hashseed=os.environ.get("PYTHONHASHSEED"),
                          conditions="one untimed warmup per case; GC before each repeat; count and proof construction timed; parser, JSON and certificate replay excluded",
                          workloads=workloads), indent=2))


if __name__ == "__main__":
    main()
