"""Exhaustive independent oracle for a small clock window."""
from itertools import combinations_with_replacement
from matching import options


def brute(left, right, window):
    solutions = []
    def visit(i, used, edges, cost):
        if i == len(left):
            solutions.append(((len(edges), -cost), frozenset(edges)))
            return
        visit(i + 1, used, edges, cost)
        for j, t in enumerate(right):
            gap = abs(left[i] - t)
            if j not in used and gap <= window:
                visit(i + 1, used | {j}, edges | {(i, j)}, cost + gap)
    visit(0, set(), set(), 0)
    best = max(score for score, _ in solutions)
    opt = [edges for score, edges in solutions if score == best]
    left_free = set().union(*(set(range(len(left))) - {i for i, _ in e} for e in opt))
    right_free = set().union(*(set(range(len(right))) - {j for _, j in e} for e in opt))
    return best, set().union(*opt), left_free, right_free


def run():
    words = [v for n in range(4) for v in combinations_with_replacement(range(4), n)]
    checks = 0
    for left in words:
        for right in words:
            for window in (0, 1, 2):
                got = options(left, right, window)
                assert (got.score, got.partners, got.optional_left, got.optional_right) == brute(left, right, window)
                checks += 1
    print(f'{checks} time-window instances agree with exhaustive matchings.')
    for a, b, w in [([0, 3], [2, 5], 2), ([0, 1], [2, 3], 3), ([0, 0], [0], 0)]:
        r = options(a, b, w)
        print(f'{a} vs {b}, tolerance {w}: {r.score[0]} pairs, {-r.score[1]} minutes; possible {sorted(r.partners)}, optional left {sorted(r.optional_left)}')


if __name__ == '__main__':
    run()
