"""Write raw process CPU times and cell counts, comparing runs on identical input."""
import csv
import platform
import random
import sys
from time import process_time_ns
from frechet import decide, exact, squared


def cases(n):
    base = [(i, 0) for i in range(n)]
    for name, split in (("quarter", n // 4), ("half", n // 2), ("last", n - 1)):
        a = [(i, 2 if i >= split else 0) for i in range(n)]
        yield name, a, base, 1
    yield "parallel", [(i, 1) for i in range(n)], base, 1
    yield "dense", base, base, n * n
    yield "reverse", base, base[::-1], 0
    # Last row contains reachable (n-1,0), while the terminal cell is unreachable.
    yield "blocked_end", [(0, 0)] * n, [(0, 0)] * (n - 1) + [(2, 0)], 1


def distance_scan(a, b, rows):
    # Independent control: one distance per visited cell and no connectivity state.
    checksum = 0
    for i in range(rows):
        for q in b:
            checksum += squared(a[i], q)
    return checksum


def run():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("python", "case", "n", "threshold_sq", "exact_sq", "reachable", "dead_row",
                     "repeat", "order", "method", "distance_evaluations", "cpu_ns"))
    rng = random.Random(991)
    for n in (64, 128, 256):
        for name, a, b, threshold in cases(n):
            optimum = exact(a, b)
            answer = decide(a, b, threshold)
            reachable, cells, dead = answer
            assert (optimum <= threshold) == reachable
            methods = [
                ("exact", lambda: exact(a, b), n * n),
                ("decide", lambda: decide(a, b, threshold), cells),
                ("distance_full", lambda: distance_scan(a, b, n), n * n),
                ("distance_prefix", lambda: distance_scan(a, b, cells // n), cells)]
            # Warm every kernel once, then randomize the four orders in each block.
            for _, method, _ in methods:
                method()
            for trial in range(5):
                rng.shuffle(methods)
                for pos, (label, method, count) in enumerate(methods):
                    start = process_time_ns()
                    value = method()
                    elapsed = process_time_ns() - start
                    if label == "exact":
                        assert value == optimum
                    elif label == "decide":
                        assert value == answer
                    writer.writerow((platform.python_version(), name, n, threshold, optimum, int(reachable),
                                     dead, trial, pos, label, count, elapsed))


if __name__ == "__main__":
    run()
