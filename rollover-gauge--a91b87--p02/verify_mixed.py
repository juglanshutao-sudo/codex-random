"""Retain the unequal-gap trajectory challenge raised in independent review."""
import json
from itertools import product
from random import Random

from gauge import analyze


def verify():
    rng = Random(1709)
    unique = ambiguous = impossible = comparisons = 0
    for _ in range(2500):
        modulus, n, rate = rng.randint(2, 7), rng.randint(2, 5), rng.randint(0, 3)
        gaps = [rng.randint(1, 4) for _ in range(n)]
        marks = [rng.randrange(modulus) for _ in range(n + 1)]
        rows = [{"minute": sum(gaps[:i]), "reading": mark} for i, mark in enumerate(marks)]
        total = rng.randint(0, rate * sum(gaps) + 1)
        options = [[x for x in range(rate * gap + 1) if (marks[i] + x) % modulus == marks[i+1]]
                   for i, gap in enumerate(gaps)]
        paths = [path for path in product(*options) if sum(path) == total]
        if len(paths) == 1:
            unique += 1
        elif paths:
            ambiguous += 1
        else:
            impossible += 1
        result = analyze({"modulus": modulus, "max_ticks_per_minute": rate,
                          "readings": rows, "total_ticks": total})
        for i, row in enumerate(result["intervals"]):
            found = row["anchored"]
            obtained = set(range(found["first"], found["last"] + 1, modulus)) if found["count"] else set()
            expected = {path[i] for path in paths}
            if obtained != expected:
                raise AssertionError((rows, rate, total, i, obtained, expected))
            comparisons += 1
    return {"cases": unique + ambiguous + impossible, "unique_paths": unique,
            "multiple_paths": ambiguous, "impossible": impossible,
            "intervals_compared": comparisons, "mismatches": 0}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
