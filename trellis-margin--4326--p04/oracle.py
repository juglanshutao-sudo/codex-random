"""Independent direct-polynomial codebook; intentionally exponential for <=6 bits."""
import math
from itertools import product


def reference_word(message):
    generators = [(0, 1, 2), (0, 2)]
    parity = []
    for index in range(len(message) + 2):
        for powers in generators:
            total = sum(message[index - lag] for lag in powers
                        if 0 <= index - lag < len(message))
            parity.append(total % 2)
    return tuple(parity)


def ml_set(rx, mode):
    size = len(rx) // 2 - 2
    if size not in range(1, 7) or len(rx) % 2:
        raise ValueError("oracle supports messages of 1 through 6 bits")
    if mode not in ("hard", "soft"):
        raise ValueError("unknown metric")
    costs = {}
    for word in product((0, 1), repeat=size):
        coded = reference_word(word)
        if mode == "hard":
            cost = sum((y < 0) != bit for bit, y in zip(coded, rx))
        else:
            cost = math.fsum((y - (1 - 2 * bit)) ** 2 for bit, y in zip(coded, rx))
        costs[word] = cost
    best = min(costs.values())
    return {word for word, cost in costs.items() if cost == best}
