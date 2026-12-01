"""Tiny-instance independent oracle and measured paired scheduling trials."""
import csv
from functools import lru_cache
import random
import sys
from time import perf_counter_ns

from scheduler import Line, free_gaps, schedule


def oracle(lines, blocked):
    @lru_cache(None)
    def visit(i, finish):
        if i == len(lines):
            return 0, 0, -finish
        line = lines[i]
        best = visit(i + 1, finish)
        for start in range(max(finish, line.start), line.end - line.duration + 1):
            end = start + line.duration
            if any(t in blocked for t in range(start, end)):
                continue
            weight, count, neg_finish = visit(i + 1, end)
            best = max(best, (weight + line.weight, count + 1, neg_finish))
        return best
    weight, count, neg_finish = visit(0, 0)
    return weight, count, -neg_finish


def trial(seed):
    if seed == -1:
        return 6, [], [Line(str(i), 'sample', 0, 6, d, w)
                       for i, (d, w) in enumerate([(6, 3), (3, 2), (3, 2)])]
    rng = random.Random(seed)
    length = rng.randint(8, 18)
    intervals, lines = [], []
    for _ in range(rng.randint(0, 4)):
        a = rng.randrange(length)
        intervals.append((a, rng.randint(a + 1, length)))
    for i in range(rng.randint(1, 6)):
        a = rng.randrange(length)
        b = rng.randint(a + 1, length)
        lines.append(Line(str(i), 'sample', a, b, rng.randint(1, 7), rng.randint(0, 6)))
    return length, intervals, lines


def main():
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['seed', 'length_ms', 'candidates', 'occupied', 'dp_score', 'oracle_score',
                     'greedy_score', 'widest_frontier', 'dp_ns', 'oracle_ns', 'greedy_ns'])
    for seed in [-1, *range(7100, 7400)]:
        length, occupied, lines = trial(seed)
        blocked = {t for a, b in occupied for t in range(a, b)}
        t0 = perf_counter_ns()
        takes, dp, width = schedule(lines, free_gaps(length, occupied))
        t1 = perf_counter_ns()
        truth = oracle(lines, blocked)
        t2 = perf_counter_ns()
        finish = count = weight = 0
        for line in lines:
            for start in range(max(finish, line.start), line.end - line.duration + 1):
                if not any(t in blocked for t in range(start, start + line.duration)):
                    weight += line.weight
                    count += 1
                    finish = start + line.duration
                    break
        greedy = weight, count, finish
        t3 = perf_counter_ns()
        if dp != truth or (seed == -1 and (dp != (4, 2, 6) or greedy != (3, 1, 6))):
            raise AssertionError((seed, dp, truth, greedy))
        for k, take in enumerate(takes):
            line = lines[take.line]
            assert line.start <= take.start < take.end <= line.end
            assert take.end - take.start == line.duration
            assert not any(t in blocked for t in range(take.start, take.end))
            if k:
                assert takes[k-1].end <= take.start and takes[k-1].line < take.line
        writer.writerow([seed, length, len(lines), len(occupied), dp, truth, greedy, width,
                         t1-t0, t2-t1, t3-t2])


if __name__ == '__main__':
    main()
