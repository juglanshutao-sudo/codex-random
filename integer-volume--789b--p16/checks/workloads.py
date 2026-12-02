"""Deterministic examples and dense benchmark inputs."""
import json
import random
from math import prod
from pathlib import Path


def grid_cofactor(side):
    n = side*side
    laplacian = [[0]*n for _ in range(n)]
    for y in range(side):
        for x in range(side):
            i = y*side + x
            for dx, dy in [(1, 0), (0, 1)]:
                if x+dx < side and y+dy < side:
                    j = (y+dy)*side + x+dx
                    laplacian[i][i] += 1
                    laplacian[j][j] += 1
                    laplacian[i][j] = laplacian[j][i] = -1
    return [row[:-1] for row in laplacian[:-1]]


def oriented_basis():
    diagonal = [1_000_000_007, 17, 23, 41, 65537, 2147483647]
    rows = [[v if i == j else 0 for j in range(len(diagonal))]
            for i, v in enumerate(diagonal)]
    for i, j, k in [(0,1,-5),(2,0,3),(3,4,7),(4,5,-11),(1,3,9),(5,2,8),(4,1,4)]:
        rows[i] = [a+k*b for a, b in zip(rows[i], rows[j])]
    rows[0], rows[1] = rows[1], rows[0]
    return rows, -prod(diagonal)


def dense(size, bits, seed):
    randomizer = random.Random(seed)
    width = (1 << bits) - 1
    return [[randomizer.randint(-width, width) for _ in range(size)] for _ in range(size)]


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "examples"
    for name, sample in [("grid-4x4", grid_cofactor(4)), ("oriented-basis", oriented_basis()[0])]:
        (target / f"{name}.json").write_text(json.dumps(sample, separators=(",", ":")) + "\n")
