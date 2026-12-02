"""Exhaustive differential audit; run from any directory. SciPy is optional."""
import argparse
import itertools
import json
import platform
import random
import time
from pathlib import Path

from solve import solve
from verify import verify


def instance(matrix, columns):
    return {"tasks": [f"T{i}" for i in range(len(matrix))],
            "resources": [f"R{i}" for i in range(columns)], "costs": matrix}


def oracle(matrix, columns):
    """Enumerate every injection; shares neither potentials nor search with the solver."""
    best = None
    for choice in itertools.permutations(range(columns), len(matrix)):
        costs = [row[col] for row, col in zip(matrix, choice)]
        if None not in costs:
            total = sum(costs)
            if best is None or total < best:
                best = total
    return best


def compare(problem, expected):
    proof = solve(problem)
    verify(problem, proof)
    if expected is None:
        if proof["status"] != "infeasible":
            raise AssertionError((problem, proof, "expected infeasible"))
        return 0
    if proof["status"] != "optimal" or proof["cost"] != expected:
        raise AssertionError((problem, proof, expected))
    return 1


def tally(results):
    outcomes = list(results)
    optimal = sum(outcomes)
    return {"cases": len(outcomes), "optimal": optimal, "infeasible": len(outcomes) - optimal}


def exhaustive(rows, cols):
    for cells in itertools.product((None, -2, 0), repeat=rows * cols):
        matrix = [list(cells[i*cols:(i+1)*cols]) for i in range(rows)]
        yield compare(instance(matrix, cols), oracle(matrix, cols))


def shifted_trials():
    rng = random.Random(305792)
    for _ in range(600):
        rows, cols = rng.randrange(1, 7), rng.randrange(1, 8)
        matrix = [[None if rng.random() < .42 else rng.randint(-30, 50)
                   for _ in range(cols)] for _ in range(rows)]
        expected = oracle(matrix, cols)
        yield compare(instance(matrix, cols), expected)
        # Shift each task's costs by an independent huge signed constant.
        # All full assignments use every shift exactly once.
        shifts = [rng.randint(-5, 5) * 10**60 for _ in range(rows)]
        matrix_order = list(range(rows))
        column_order = list(range(cols))
        rng.shuffle(matrix_order)
        rng.shuffle(column_order)
        shifted = [[None if matrix[i][j] is None else matrix[i][j] + shifts[i]
                    for j in column_order] for i in matrix_order]
        yield compare(instance(shifted, cols), None if expected is None else expected + sum(shifts))


def scipy_trials():
    import numpy as np
    from scipy.optimize import linear_sum_assignment

    rng = random.Random(529842)
    for rows, cols in ((1, 10), (6, 9), (13, 9), (25, 25), (45, 64), (80, 80)):
        for rate in (.02, .15, .7, 1):
            for _ in range(5):
                matrix = [[rng.randint(-20000, 60000) if rng.random() < rate else None
                           for _ in range(cols)] for _ in range(rows)]
                values = np.array([[np.inf if edge is None else edge for edge in row]
                                   for row in matrix], dtype=float)
                try:
                    left, right = linear_sum_assignment(values)
                except ValueError as error:
                    if "infeasible" not in str(error).lower():
                        raise
                    expected = None
                else:
                    expected = int(values[left, right].sum()) if len(left) == rows else None
                yield compare(instance(matrix, cols), expected)


def main():
    parser = argparse.ArgumentParser(description="独立穷举、小图变换与第三方解算器交叉核对")
    parser.add_argument("--scipy", action="store_true", help="加跑独立 SciPy 对照")
    args = parser.parse_args()
    started = time.perf_counter()
    report = {"python": platform.python_version(), "alphabet": [None, -2, 0], "exhaustive": {}}
    for rows, cols in ((0, 0), (0, 3), (3, 0), (1, 2), (2, 2), (2, 3), (3, 2), (3, 3)):
        report["exhaustive"][f"{rows}x{cols}"] = tally(exhaustive(rows, cols))
    report["permutation_and_row_shift_seed_305792"] = tally(shifted_trials())
    if args.scipy:
        import numpy
        import scipy

        report["scipy_version"] = scipy.__version__
        report["numpy_version"] = numpy.__version__
        report["scipy_seed_529842"] = tally(scipy_trials())
    example = json.loads((Path(__file__).parent / "examples/ortools-reference.json").read_text())
    compare(example, 265)
    report["published_ortools_cost"] = 265
    report["seconds"] = round(time.perf_counter() - started, 3)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
