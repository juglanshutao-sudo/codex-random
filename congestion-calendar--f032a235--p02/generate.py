"""Synthetic DAG families and exact replay parameters."""
import itertools
import random

from model import Project


def grid(sizes=(12, 30, 60)):
    return list(itertools.product(sizes, (1, 3), ("sparse", "dense"), ("light", "heavy")))


def instance(n, nr, density, intensity, seed):
    rng = random.Random(seed)
    resources = [f"r{i + 1}" for i in range(nr)]
    ids = [f"T{i + 1:02d}" for i in range(n)]
    rng.shuffle(ids)
    edge_p = (1.5 if density == "sparse" else 4.5) / (n - 1)
    lo, hi = (1, 3) if intensity == "light" else (3, 8)
    tasks = []
    for i, key in enumerate(ids):
        after = [j for j in ids[:i] if rng.random() < edge_p]
        duration = rng.randint(1, 7)
        demand = [rng.randint(lo, hi) if rng.random() < 0.7 else 0 for _ in resources]
        if not any(demand):
            demand[rng.randrange(nr)] = rng.randint(lo, hi)
        tasks.append(dict(id=key, after=after, duration=duration, demand=dict(zip(resources, demand))))
    return dict(capacity=dict.fromkeys(resources, 10), tasks=tasks)


def project(cell, seed):
    return Project.read(instance(*cell, seed))


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int, choices=(8, 12, 30, 60))
    parser.add_argument("resources", type=int, choices=(1, 3))
    parser.add_argument("density", choices=("sparse", "dense"))
    parser.add_argument("intensity", choices=("light", "heavy"))
    parser.add_argument("seed", type=int)
    a = parser.parse_args()
    print(json.dumps(instance(a.n, a.resources, a.density, a.intensity, a.seed), indent=2))
