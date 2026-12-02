"""V0 check of the finite bootstrap CDF and a prespecified coarse-grid cell."""
from collections import Counter
from itertools import product
from math import comb, floor
from random import Random
import json


def cdf_num(n, j):
    return sum(comb(n, k) * j**k * (n-j)**(n-k) for k in range(n//2+1, n+1))


def ranks(n):
    return [next(j for j in range(1, n+1) if 40*cdf_num(n, j) >= t*n**n)
            for t in (1, 39)]


def run():
    result = {}
    for n in (3, 5):
        counts = Counter(sorted(seq)[n//2] for seq in product(range(1, n+1), repeat=n))
        exact = [cdf_num(n, j) for j in range(1, n+1)]
        assert exact == [sum(counts[i] for i in range(1,j+1)) for j in range(1,n+1)]
        result[str(n)] = {"resample_count": n**n, "cdf_numerators": exact, "ranks": ranks(n)}
    n = 51
    lower, upper = ranks(n)
    pairs = []
    for seed in range(8300, 8332):
        rng = Random(seed)
        xs = sorted(rng.gauss(0, 1) for _ in range(n))
        raw = [xs[lower-1], xs[upper-1]]
        rounded = [0.4+2*floor((x-0.4)/2+0.5) for x in raw]
        pairs.append([seed, raw, rounded])
    result["pilot"] = {"n": n, "width": 2, "offset": 0.4, "ranks": [lower, upper],
                       "columns": ["seed", "raw_interval", "rounded_interval"], "rows": pairs}
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
