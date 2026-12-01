"""Small-instance reference solvers. Deliberately independent from seat.py."""
from fractions import Fraction
from itertools import combinations


def compositions(total, groups):
    """All weak compositions, via placement of bars among stars."""
    for bars in combinations(range(total + groups - 1), groups - 1):
        cuts = (-1,) + bars + (total + groups - 1,)
        yield tuple(right - left - 1 for left, right in zip(cuts, cuts[1:]))


def hamilton_oracle(population, house):
    """Find every integer allocation minimizing sum of squared quota errors."""
    total = sum(population)
    best = None
    winners = set()
    for seats in compositions(house, len(population)):
        error = sum((total * a - house * p) ** 2 for a, p in zip(seats, population))
        if best is None or error < best:
            best = error
            winners = {seats}
        elif error == best:
            winners.add(seats)
    return winners


def divisor_oracle(population, house, method):
    """Globally sort all potentially awarded seat claims using exact rationals."""
    claims = []
    for group, people in enumerate(population):
        for seat in range(house):
            denominator = seat + 1 if method == 'jefferson' else 2 * seat + 1
            claims.append((-Fraction(people, denominator), group))
    seats = [0] * len(population)
    for _, group in sorted(claims)[:house]:
        seats[group] += 1
    return tuple(seats)


if __name__ == '__main__':
    census = (2560, 3315, 995, 5012)
    assert hamilton_oracle(census, 20) == {(4, 6, 2, 8)}
    assert divisor_oracle(census, 20, 'webster') == (4, 6, 2, 8)
    assert divisor_oracle(census, 20, 'jefferson') == (4, 6, 1, 9)
    print('Census 20-seat example: Hamilton/Webster 4,6,2,8; Jefferson 4,6,1,9')
    figure = (53, 33, 14)
    assert hamilton_oracle(figure, 10) == {(5, 3, 2)}
    assert hamilton_oracle(figure, 11) == {(6, 4, 1)}
    print('Janson–Linusson figure 1: (5,3,2) -> (6,4,1)')
    assert len(hamilton_oracle((1, 1, 1), 2)) == 3
    print('Three-way cutoff tie for two seats: all three outcomes recovered')
