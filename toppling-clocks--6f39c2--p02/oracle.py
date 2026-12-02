"""Independent exhaustive reference for the four-site open square."""
from functools import lru_cache
from itertools import product

from sandpile import measure, neighbors

# Row-major matrix for a single toppling; two grains leave at every vertex.
CHANGES = ((-4, 1, 1, 0), (1, -4, 0, 1), (1, 0, -4, 1), (0, 1, 1, -4))


@lru_cache(maxsize=None)
def all_legal(state):
    endings = set()
    for i, height in enumerate(state):
        if height < 4:
            continue
        child = tuple(a+b for a, b in zip(state, CHANGES[i]))
        for final, counts in all_legal(child):
            total = list(counts)
            total[i] += 1
            endings.add((final, tuple(total)))
    return endings or {(state, (0, 0, 0, 0))}


def exhaustive():
    samples, nonzero = 0, 0
    for state in product(range(4), repeat=4):
        for site in range(4):
            added = list(state)
            added[site] += 1
            endings = all_legal(tuple(added))
            result = measure(list(state), site, neighbors(2))
            expected = (tuple(result["final"]), tuple(result["odometer"]))
            if endings != {expected} or result["lost"] != 2*result["size"]:
                raise ArithmeticError(f"2x2 disagreement for {state} + {site}")
            samples += 1
            nonzero += result["size"] > 0
    return dict(board_site_cases=samples, nonzero_cases=nonzero,
                distinct_intermediate_states=all_legal.cache_info().currsize)


if __name__ == "__main__":
    import json
    print(json.dumps(exhaustive(), indent=2))
