"""Measure the exact solver on long synthetic teaching-video timelines."""
import csv
import random
import sys
import time
from scheduler import Line, free_gaps, schedule


def main():
    w = csv.writer(sys.stdout, lineterminator='\n')
    w.writerow(['candidates', 'seed', 'selected', 'weight', 'peak_frontier', 'time_ns'])
    for n in (60, 180, 360):
        for seed in range(11, 16):
            rng = random.Random(seed)
            duration = n * 2000 + 10000
            gaps = free_gaps(duration, [(i, i + 3400) for i in range(1000, duration - 3500, 15000)])
            lines = []
            for i in range(n):
                a = i * 2000 + rng.randrange(1500)
                lines.append(Line(str(i), 'example', a, min(a + rng.randint(3000, 9000), duration),
                                  rng.randint(1500, 4500), rng.randint(0, 9)))
            start = time.perf_counter_ns()
            takes, (weight, count, _), peak = schedule(lines, gaps)
            elapsed = time.perf_counter_ns() - start
            assert len(takes) == count
            w.writerow([n, seed, count, weight, peak, elapsed])


if __name__ == '__main__':
    main()
