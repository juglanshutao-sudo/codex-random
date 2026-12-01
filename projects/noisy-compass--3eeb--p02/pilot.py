"""V0: exact four-position adversarial trace with a single flipped response."""
import json
from fractions import Fraction


def trace():
    truth = 3
    weights = [Fraction(1, 4)] * 4
    rows = []
    lo, hi = 0, 3
    for i in range(5):
        cut = min(range(1, 4), key=lambda c: abs(sum(weights[:c]) - Fraction(1, 2)))
        answer = (truth < cut) ^ (i == 0)
        weights = [w * (3 if (k < cut) == answer else 1) for k, w in enumerate(weights)]
        total = sum(weights)
        weights = [w / total for w in weights]
        if lo < hi:
            mid = (lo + hi + 1) // 2
            if (truth < mid) ^ (i == 0):
                hi = mid - 1
            else:
                lo = mid
        rows.append(dict(step=i + 1, cut=cut, left=answer, truth_weight=str(weights[truth]),
                         hard_interval=[lo, hi], probabilities=[str(w) for w in weights]))
    assert rows[0]["hard_interval"] == [0, 1]
    assert weights[truth] > Fraction(1, 2)
    return dict(truth=truth, assumed_flip="1/4", rows=rows)


if __name__ == "__main__":
    print(json.dumps(trace(), indent=2))
