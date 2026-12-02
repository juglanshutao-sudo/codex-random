"""V0 feasibility spike, three fixed inputs only; independent of the census."""
from fractions import Fraction


def probe(votes, house):
    quotas = [Fraction(v * house, sum(votes)) for v in votes]
    seats = [int(q) for q in quotas]
    order = sorted(range(len(votes)), key=lambda i: seats[i] - quotas[i])
    for i in order[:house - sum(seats)]:
        seats[i] += 1
    return seats


if __name__ == "__main__":
    for votes, house in [((1, 1), 1), ((5, 3, 1), 4), ((5, 3, 1), 5)]:
        seats = probe(votes, house)
        assert sum(seats) == house
        print(votes, house, seats)
