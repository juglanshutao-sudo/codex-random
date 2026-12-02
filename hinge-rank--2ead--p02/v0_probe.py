"""Original feasibility checks; run independently of the CLI."""
from itertools import combinations
from rigidity import generic_basis, rank, rigidity_matrix

square = [(0, 0), (2, 0), (2, 2), (0, 2)]
rim = [(0, 1), (1, 2), (2, 3), (0, 3)]
triangle = [(0, 1), (0, 2), (1, 2)]
cases = [
    ("four-bar square", square, rim, (4, 4)),
    ("diagonal square", square, rim + [(0, 2)], (5, 5)),
    ("triangle", square[:3], triangle, (3, 3)),
    ("collinear triangle", [(0, 0), (1, 0), (2, 0)], triangle, (3, 2)),
    ("K4 plus leaf", square + [(3, 1)], list(combinations(range(4), 2)) + [(1, 4)], (6, 6)),
]
for name, points, bars, expected in cases:
    result = len(generic_basis(len(points), bars)[0]), rank(rigidity_matrix(points, bars), 2 * len(points))
    assert result == expected, (name, result, expected)
    print(f"{name:20} m={len(bars)} threshold={2*len(points)-3} generic={result[0]} realized={result[1]}")
