"""Exhaustively test the value of timing look-ahead on tiny phrases."""
import csv
import itertools
import sys


def legal(positions, end):
    played = [0, *(v for v in positions if v is not None), end]
    return all(b - a >= 3 for a, b in zip(played, played[1:]))


def value(source, arrangement):
    return arrangement.count(None), sum((s - t) ** 2 for s, t in zip(source, arrangement) if t is not None)


def compare(source, end):
    options = [sorted(range(max(1, s - 1), min(end, s + 2)), key=lambda p: (abs(p - s), p)) + [None] for s in source]
    greedy = []
    for choices in options:
        greedy.append(next(p for p in choices if legal(greedy + [p], end)))
    best = min((p for p in itertools.product(*options) if legal(p, end)), key=lambda p: value(source, p))
    return value(source, greedy), value(source, best)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["ticks", "greedy_omitted", "greedy_sse", "exact_omitted", "exact_sse"])
    for notes in itertools.combinations(range(1, 12), 3):
        greedy_score, optimal_score = compare(notes, 12)
        writer.writerow(["-".join(map(str, notes)), *greedy_score, *optimal_score])
