"""An independent path-by-path evaluation of the policy and the DP/odds baselines."""
import itertools
import json
import math
import random

from stopping import odds_threshold, optimal_value, selected_position, suffix_scores


def enumerate_scores(probs):
    score = [0.0] * len(probs)
    none = 0.0
    for bits in itertools.product((0, 1), repeat=len(probs)):
        weight = math.prod(p if bit else 1 - p for bit, p in zip(bits, probs))
        if not any(bits):
            none += weight
            continue
        last = max(i for i, bit in enumerate(bits) if bit)
        for threshold in range(len(bits)):
            if selected_position(bits, threshold) == last:
                score[threshold] += weight
    return score, none


def verify():
    rng = random.Random(1977)
    instances = paths = 0
    error = 0.0
    for n in range(1, 11):
        samples = [[0.0] * n, [1.0] * n, [0.5] * n, [1.0 / (n + 1)] * n,
                   [float(i % 2) for i in range(n)], [rng.random() for _ in range(n)]]
        samples.extend([rng.choice([0, .125, .25, .5, .75, 1]) for _ in range(n)] for _ in range(6))
        for probs in samples:
            enumerated, none = enumerate_scores(probs)
            scores, zero = suffix_scores(probs)
            optimum = max(enumerated)
            delta = max(abs(zero - none), abs(optimum - scores[odds_threshold(probs)]),
                        abs(optimum - optimal_value(probs)),
                        max(abs(a - b) for a, b in zip(enumerated, scores)))
            if delta > 1e-12:
                raise AssertionError((probs, delta))
            error = max(error, delta)
            instances += 1
            paths += 2 ** n
    return dict(instances=instances, enumerated_paths=paths, max_absolute_error=error)


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
