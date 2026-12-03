"""Independent enumeration of the brief's two districts, using four cells."""
import json
from itertools import product
from fractions import Fraction


def tables(n, a, y):
    return [cells for cells in product(range(n + 1), repeat=4)
            if sum(cells) == n and sum(cells[:2]) == a
            and cells[0] + cells[2] == y]


def enumerate_pair(margins):
    solutions = []
    for blocks in product(*(tables(*m) for m in margins)):
        a, b, c, d = map(sum, zip(*blocks))
        solutions.append((Fraction(a, a + b) - Fraction(c, c + d), blocks))
    return {
        'margins': margins, 'cell_order': ['A_yes', 'A_no', 'B_yes', 'B_no'],
        'allocations': len(solutions), 'attainable_differences': sorted(
            {str(s[0]) for s in solutions}, key=Fraction),
        'lower_witness': min(solutions)[1], 'upper_witness': max(solutions)[1]
    }


if __name__ == '__main__':
    fine = [(10, 2, 4), (10, 8, 6)]
    print(json.dumps({'fine': enumerate_pair(fine),
                      'pooled': enumerate_pair([tuple(map(sum, zip(*fine)))])},
                     indent=2))
