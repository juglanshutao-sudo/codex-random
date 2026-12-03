"""Prove the sign, grid integration and published coefficient before the sweep."""
import json

import numpy as np


def square(n):
    """Direct dense assembly on a unit square, independent of the V1 transform."""
    side = n - 1
    size = side ** 2
    matrix = np.diag(np.full(size, 4.0))
    for y in range(side):
        for x in range(side):
            i = y * side + x
            for dy, dx in [(0, 1), (1, 0)]:
                if y + dy < side and x + dx < side:
                    j = (y + dy)*side + x + dx
                    matrix[i, j] = matrix[j, i] = -1
    interior = np.linalg.solve(n*n*matrix, np.full(size, 2.0))
    return float(interior.max()), float(2*interior.sum()/n**2)


def main():
    peak, torque = square(2)
    assert peak == 1/8 and torque == 1/16
    values = {str(n): square(n)[1] for n in [4, 8, 16]}
    rounded = 0.1406
    errors = [abs(v-rounded) for v in values.values()]
    assert errors[2] < errors[1] < errors[0] and errors[2]/rounded < 0.02
    print(json.dumps({"node_field": peak, "one_node_J": torque,
                      "convergence_square_J": values, "published_square_beta": rounded}, indent=2))


if __name__ == "__main__":
    main()
