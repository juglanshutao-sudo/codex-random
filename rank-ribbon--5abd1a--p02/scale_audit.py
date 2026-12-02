"""Explore the strictly increasing relabeling that takes grid to lobes."""
import json

from rankribbon import DEFAULT_PERCENTS, Medoid, Reservoir
from study import CAPACITY, N, ORDERS, SEEDS, permute, population


def audit():
    coordinates = population("lobes")
    output = []
    for order in ORDERS:
        indexes = permute(range(N), order)
        grid, lobes = Medoid(CAPACITY), Medoid(CAPACITY)
        for i in indexes:
            grid.add(i)
            lobes.add(coordinates[i])
        matched = 0
        for seed in SEEDS:
            source, transformed = Reservoir(CAPACITY, seed), Reservoir(CAPACITY, seed)
            for i in indexes:
                source.add(i)
                transformed.add(coordinates[i])
            assert list(transformed.values) == [coordinates[i] for i in source.values]
            for q in DEFAULT_PERCENTS:
                assert transformed.quantile(q) == coordinates[source.quantile(q)]
                matched += 1
        output.append(dict(order=order, seed_query_rank_matches=matched,
                           grid_dense_reps=sum(i < 3*N//4 for i in grid.values),
                           lobes_dense_reps=sum(v < coordinates[3*N//4] for v in lobes.values),
                           lobes_q100=lobes.quantile(100), actual_max=coordinates[-1]))
    return output


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
