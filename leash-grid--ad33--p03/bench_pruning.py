"""Paired AB/BA and full/early Boolean kernels on identical point sequences."""
import csv
import platform
import random
import sys
from time import process_time_ns
from frechet import decide, exact


def cases():
    for k in (1, 25, 50, 98):
        yield f"square100_k{k}", 100, 100, k, 0
    yield "square256_quarter", 256, 256, 64, 1
    yield "unequal_quarter", 96, 160, 24, 1
    yield "unequal_late", 96, 160, 94, 1
    yield "unequal_tolerated", 96, 160, 24, 4


def run():
    fields = ("case", "orientation", "rows", "columns", "spike_index_in_A", "threshold_sq",
              "exact_sq", "trial", "order", "early_stop", "reachable", "first_dead_row",
              "cells", "cpu_ns", "python", "system")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(fields)
    rng = random.Random(33604)
    for name, m, n, spike, threshold in cases():
        a = [(0, 0)] * m
        a[spike] = (0, 2)
        b = [(0, 0)] * n
        assert a[0] == b[0] == a[-1] == b[-1]
        assert exact(a, b) == exact(b, a) == 4
        configurations = [(label, left, right, flag) for label, left, right in
                          (("AB", a, b), ("BA", b, a)) for flag in (True, False)]
        for _, left, right, early in configurations:
            decide(left, right, threshold, early_stop=early)
        for trial in range(9):
            rng.shuffle(configurations)
            for order, (label, left, right, early) in enumerate(configurations):
                start = process_time_ns()
                reachable, cells, dead = decide(left, right, threshold, early_stop=early)
                elapsed = process_time_ns() - start
                expected_dead = spike if threshold < 4 and label == "AB" else None
                expected_rows = expected_dead + 1 if early and expected_dead is not None else len(left)
                assert reachable == (4 <= threshold)
                assert dead == expected_dead and cells == expected_rows * len(right)
                writer.writerow((name, label, len(left), len(right), spike, threshold, 4, trial, order,
                                 int(early), int(reachable), dead, cells, elapsed,
                                 platform.python_version(), platform.system() + "-" + platform.machine()))


if __name__ == "__main__":
    run()
