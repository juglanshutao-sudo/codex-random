"""Optional numerical oracle. python -B -m evidence.oracle (requires SymPy)."""
import json
from fractions import Fraction
from random import Random

import sympy as sp

from piforge import derive, verify


def main():
    rng = Random(37015)
    counts = {}
    cases = 0
    for d in range(6):
        for n in range(1, 8):
            for mode in ("random", "repeated_column", "zero"):
                grid = [[Fraction(rng.randint(-5, 5), rng.randint(1, 9))
                         for _ in range(n)] for _ in range(d)]
                for row in grid:
                    if mode == "repeated_column":
                        row[-1] = row[0]
                    if mode == "zero":
                        row[:] = [0] * n
                raw = {"dimensions": [f"d{i}" for i in range(d)], "variables": [
                    {"name": f"x{j}", "powers": {f"d{i}": str(grid[i][j]) for i in range(d)}}
                    for j in range(n)]}
                cert = derive(raw)
                verify(raw, cert)
                D = sp.Matrix(d, n, lambda i, j: sp.Rational(str(grid[i][j])))
                _, pivots = D.rref()
                ref = D.nullspace()
                B = sp.Matrix(n, len(ref), lambda i, j: sp.Rational(cert["B"][i][j]))
                assert cert["pivots"] == [f"x{j}" for j in pivots]
                assert cert["rank"] == len(pivots)
                assert D * B == sp.zeros(d, len(ref))
                assert B.rank() == len(ref)
                assert B.row_join(sp.Matrix.hstack(*ref)).rank() == len(ref) if ref else B.cols == 0
                cases += 1
                counts[mode] = counts.get(mode, 0) + 1
    print(json.dumps({"oracle": "SymPy", "version": sp.__version__, "seed": 37015,
                      "cases": cases, "passed": counts}, indent=2))


if __name__ == "__main__":
    main()
