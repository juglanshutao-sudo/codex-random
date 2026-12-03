"""Two different oscillator systems, identical pair observations, all rational."""
import json
from fractions import Fraction
from itertools import combinations

base = [
    [1, -1, 1, -1, 1, -1, 1, -1],
    [1, 1, -1, -1, 1, 1, -1, -1],
    [1, -1, -1, 1, 1, -1, -1, 1],
]
common = [2, 2, 2, 2, -2, -2, -2, -2]
shifted = [[a + x for a, x in zip(row, common)] for row in base]


def variance(row):
    mean = Fraction(sum(row), len(row))
    return sum((x - mean) ** 2 for x in row) / (len(row) - 1)


def differences(rows):
    return [[x - y for x, y in zip(rows[i], rows[j])]
            for i, j in combinations(range(3), 2)]


def witness():
    old, new = differences(base), differences(shifted)
    return {"world_1": base, "world_2": shifted, "added_common": common,
            "differences_ab_ac_bc": old, "equal_pair_readings": old == new,
            "world_1_sample_variances": [str(variance(row)) for row in base],
            "world_2_sample_variances": [str(variance(row)) for row in shifted],
            "variance_increase": str(variance(common))}


if __name__ == "__main__":
    print(json.dumps(witness(), indent=2))
