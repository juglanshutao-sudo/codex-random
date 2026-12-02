"""Compare actual pair multiplications in incremental and fresh full joins."""
import argparse
import csv
import sys
from statistics import median
from time import perf_counter_ns

from check import Oracle
from delta import View


def change(side, key, value, weight):
    return dict(side=side, key=str(key), value=str(value), weight=weight)


def workload(name):
    if name == "sparse":
        initial = [change(side, k, 0, 1) for k in range(5000) for side in ("left","right")]
        changes = [change(side, 17, 0, 1) for side in ("left","right")]
    else:
        width = 80
        initial = [change(side, 0, v, 1) for v in range(width) for side in ("left","right")]
        if name == "hot":
            changes = [change(side, 0, 17, 1) for side in ("left","right")]
        else:
            changes = [change(side, 0, i, -1 if i < width else 1) for i in range(width*2)
                       for side in ("left","right")]
    return initial, changes


def measure(name, repetitions):
    initial, changes = workload(name)
    timings = []
    for i in range(repetitions):
        view = View()
        view.commit(initial)
        baseline = View()
        baseline.commit(initial)
        work, old_work = {}, {}
        start = perf_counter_ns()
        baseline.commit(changes, work=old_work, adaptive=False)
        reference_time = perf_counter_ns() - start
        start = perf_counter_ns()
        view.commit(changes, work=work)
        middle = perf_counter_ns()
        # Reindex both full inputs and recompute both results from their final contents.
        fresh = Oracle(view)
        end = perf_counter_ns()
        if fresh.join != view.join or fresh.groups != view.by_left or baseline.join != view.join:
            raise ArithmeticError("full recomputation mismatch")
        timings.append([reference_time/1000, (middle-start)/1000, (end-middle)/1000])
    return [name, len(initial), len(changes), old_work["pair_products"], work["pair_products"],
            work["full_pairs"], *[round(median(column),1) for column in zip(*timings)]]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repeat", type=int, default=7)
    args = p.parse_args()
    if args.repeat < 1:
        p.error("--repeat must be positive")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case","initial_rows","input_changes","terms_products","auto_products","full_products",
                     "median_terms_us","median_auto_us","median_full_us"])
    for name in ("sparse","hot","replace"):
        writer.writerow(measure(name,args.repeat))
