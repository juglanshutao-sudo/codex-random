"""Enumerate all couplings of bounded paths without memoization as an oracle."""
import itertools
import json
import random
from frechet import certificate, decide, exact, greedy


def distance(a, b, i, j):
    return sum((x - y) ** 2 for x, y in zip(a[i], b[j]))


def all_costs(a, b, i=0, j=0, prior=0):
    cost = max(prior, distance(a, b, i, j))
    if i == len(a) - 1 and j == len(b) - 1:
        yield cost
        return
    for di, dj in ((0, 1), (1, 0), (1, 1)):
        if i + di < len(a) and j + dj < len(b):
            yield from all_costs(a, b, i + di, j + dj, cost)


def replay(a, b, path):
    assert path[0] == (0, 0) and path[-1] == (len(a) - 1, len(b) - 1)
    for (i, j), (x, y) in zip(path, path[1:]):
        assert (x - i, y - j) in ((1, 0), (0, 1), (1, 1))
    return max(distance(a, b, i, j) for i, j in path)


def study(pairs):
    results = dict(pairs=0, enumerated_couplings=0, threshold_checks=0,
                   greedy_suboptimal=0, symmetry_checks=0, repeat_insertions=0,
                   unpruned_threshold_checks=0)
    for a, b in pairs:
        costs = list(all_costs(a, b))
        optimum = min(costs)
        assert exact(a, b) == optimum
        assert exact(b, a) == optimum
        assert replay(a, b, certificate(a, b, optimum)) == optimum
        greedy_cost = replay(a, b, greedy(a, b))
        assert greedy_cost >= optimum
        for threshold in {max(0, optimum - 1), optimum, optimum + 1}:
            answer, visited, dead = decide(a, b, threshold)
            assert answer == (optimum <= threshold)
            assert visited == (len(a) if dead is None else dead + 1) * len(b)
            full = decide(a, b, threshold, early_stop=False)
            assert full == (answer, len(a) * len(b), dead)
            results["threshold_checks"] += 1
            results["unpruned_threshold_checks"] += 1
        for i in range(len(a)):
            assert exact(a[:i] + a[i:i + 1] + a[i:], b) == optimum
        for j in range(len(b)):
            assert exact(a, b[:j] + b[j:j + 1] + b[j:]) == optimum
        results["repeat_insertions"] += len(a) + len(b)
        results["symmetry_checks"] += 1
        results["greedy_suboptimal"] += int(greedy_cost > optimum)
        results["pairs"] += 1
        results["enumerated_couplings"] += len(costs)
    return results


def run():
    alphabet = ((0, 0), (1, 0), (0, 2))
    curves = [path for length in range(1, 4) for path in itertools.product(alphabet, repeat=length)]
    seed = 33603
    rng = random.Random(seed)

    def curve():
        return [(rng.randint(-5, 5), rng.randint(-5, 5)) for _ in range(rng.randint(1, 5))]

    return dict(alphabet=alphabet, exhaustive=study(itertools.product(curves, repeat=2)),
                seed=seed, random=study((curve(), curve()) for _ in range(400)))


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
