"""Independent V0 enumeration: build legal tenth-frame outcomes by rack lifetime."""
from itertools import product

def legal_tenths():
    for first in range(10):
        for second in range(11 - first):
            if first + second < 10:
                yield (first, second)
            else:
                for fill in range(11):
                    yield (first, second, fill)
    for second in range(11):
        limit = 10 if second == 10 else 10 - second
        for third in range(limit + 1):
            yield (10, second, third)

if __name__ == "__main__":
    outcomes = set(legal_tenths())
    invalid_fresh_assumption = {
        (10, b, c) for b, c in product(range(11), repeat=2)
    } - outcomes
    for outcome in [(10, 9, 1), (10, 9, 2), (10, 10, 9), (0, 10, 10), (9, 0, 1)]:
        print(outcome, "accepted" if outcome in outcomes else "rejected")
    print("legal final frames:", len(outcomes))
    print("false positives if every fill starts fresh:", len(invalid_fresh_assumption))
    assert len(outcomes) == 241 and len(invalid_fresh_assumption) == 45
