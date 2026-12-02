"""Feasibility check preregistered in docs/charter.md."""
from random import Random

if __name__ == "__main__":
    n = 64
    empty = 0
    hits = 0
    for batch in range(64):
        rng = Random(20261201 + batch)
        count = 0
        for _ in range(n):
            position = 1
            while 0 < position < 6:
                position += 1 if rng.randrange(3) == 0 else -1
            count += position == 6
        empty += count == 0
        hits += count
    print(f"upper hits {hits}/4096; zero-hit batches {empty}/64")
    print(f"analytic upper probability {1/63:.8f}; expected zero-hit batches {64*(62/63)**64:.3f}/64")
