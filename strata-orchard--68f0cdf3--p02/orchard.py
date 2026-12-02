"""Equal-budget randomized designs on the unit hypercube."""

import hashlib
import math
import random


def stream_seed(master, *labels):
    key = "/".join(map(str, (master, *labels)))
    return int.from_bytes(hashlib.sha256(key.encode("ascii")).digest()[:16], "big")


def design(method, d, n, seed):
    if d < 1 or n < 1:
        raise ValueError("dimension and sample size must be positive")
    rng = random.Random(seed)
    if method == "iid":
        return [tuple(rng.random() for _ in range(d)) for _ in range(n)]
    if method != "lhs":
        raise ValueError("method must be iid or lhs")
    columns = []
    for _ in range(d):
        strata = list(range(n))
        rng.shuffle(strata)
        columns.append([(j + rng.random()) / n for j in strata])
    return list(zip(*columns))


def components(point):
    if not point or len(point) % 2:
        raise ValueError("the model requires a positive even dimension")
    z = [math.sqrt(12) * (x - 0.5) for x in point]
    additive = math.fsum(z) / math.sqrt(len(z))
    pairs = (left * right for left, right in zip(z[::2], z[1::2]))
    interaction = math.fsum(pairs) / math.sqrt(len(z) // 2)
    return additive, interaction


def model(parts, share):
    if not 0 <= share <= 1:
        raise ValueError("interaction share must be between zero and one")
    additive, interaction = parts
    return 2 + math.sqrt(1 - share) * additive + math.sqrt(share) * interaction


def theoretical_ratio(n, share):
    if n < 2 or not 0 <= share <= 1:
        raise ValueError("n must be >= 2 and share must be in [0,1]")
    within = 1 / n**2
    interaction = 1 + (1 - within) ** 2 / (n - 1)
    return (1 - share) * within + share * interaction
