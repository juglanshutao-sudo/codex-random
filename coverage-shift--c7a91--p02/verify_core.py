"""Independent exact rational enumeration of discrete prediction rules."""
import argparse
import csv
from fractions import Fraction
from itertools import product
from pathlib import Path
import numpy as np
from conformal import radii, ordinary


def exact(scores, weights, target, level):
    for value in sorted(set(scores)):
        numerator = sum(w for s, w in zip(scores, weights) if s <= value)
        if Fraction(numerator, sum(weights) + target) >= level:
            return value
    return np.inf


def audit(output):
    with Path(output).open('w', newline='') as file:
        table = csv.writer(file)
        table.writerow(['scores', 'weights', 'test_weight', 'level', 'rational_oracle', 'implemented'])
        count = 0
        for scores, weights, level in product([(1, 2, 3), (2, 1, 1)], [(1, 1, 1), (2, 5, 3)], [Fraction(1, 2), Fraction(3, 4), Fraction(9, 10)]):
            targets = [1, 2, 4, 10, 30]
            computed = radii(scores, weights, targets, float(level))
            for target, result in zip(targets, computed):
                expected = exact(scores, weights, target, level)
                assert result == expected, (scores, weights, target, level, expected, result)
                table.writerow([scores, weights, target, str(level), expected, result])
                count += 1
                if len(set(weights)) == 1 and target == 1:
                    assert result == ordinary(scores, float(level))
    print(f'{count} exact quantiles matched, including ties, finite boundaries and infinite tails.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output')
    audit(parser.parse_args().output)
