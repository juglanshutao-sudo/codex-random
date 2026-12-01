"""V0: compare independent outcome enumeration with survival arithmetic."""
from fractions import Fraction as F


def branch(pmf, caps, deadline, cost, index=0):
    if deadline <= 0:
        return F(0)
    budget = min(caps[index], deadline)
    prob = F(0)
    for runtime, mass in pmf:
        if runtime <= budget:
            prob += mass
        elif budget + cost < deadline:
            prob += mass * branch(pmf, caps, deadline - budget - cost, cost, index + 1)
    return prob


if __name__ == '__main__':
    pmf = [(2, F(1, 3)), (6, F(2, 3))]
    for deadline, cost, expected in [(0, 0, 0), (2, 0, F(1, 3)), (5, 2, F(1, 3)),
                                     (6, 2, F(5, 9)), (7, 1, F(5, 9))]:
        answer = branch(pmf, [2, 4, 8], deadline, cost)
        print(f'D={deadline} c={cost}  branches={answer}  hand-product={expected}')
        assert answer == expected
