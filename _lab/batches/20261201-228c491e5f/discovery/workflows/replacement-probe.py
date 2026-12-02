"""Enumerator for two tiny QSO counterexamples and a wheel geometry check."""
from itertools import combinations, permutations
from math import cos, pi, sqrt
from math import dist, sin

for sent, received in (([0, 3], [2, 5]), ([0, 2], [1])):
    possibilities = []
    for k in range(min(len(sent), len(received)) + 1):
        for left in combinations(range(len(sent)), k):
            for right in permutations(range(len(received)), k):
                pairs = tuple(zip(left, right))
                deltas = [abs(sent[a] - received[b]) for a, b in pairs]
                if all(delta <= 2 for delta in deltas):
                    possibilities.append(((-k, sum(deltas)), pairs))
    objective = min(score for score, _ in possibilities)
    best = [pairs for score, pairs in possibilities if score == objective]
    print(f"QSO minutes {sent} vs {received}: count={-objective[0]}, cost={objective[1]}, optimal={best}")
    assert len(best) == (1 if len(received) == 2 else 2)

angle = 2 * pi * 3 / 16
for offset in (36, 18):
    ideal = sqrt(300**2 + 22**2 + offset**2 - 2 * 300 * 22 * cos(angle))
    direct = dist((300, 0, 0), (22 * cos(angle),22 * sin(angle), offset))
    assert abs(ideal - direct) < 1e-10
    print(f"spoke straight geometric span at {offset} mm flange offset: {direct:.6f} mm")
