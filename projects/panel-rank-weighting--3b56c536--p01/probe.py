"""Small direct enumeration, without pairwise aggregation or floating point."""
from fractions import Fraction
from itertools import permutations
import json


def losses(panel, group_balanced):
    result = {}
    for order in permutations("ABC"):
        loss = Fraction(0)
        for group in panel:
            for ballot in group:
                inversions = sum(ballot.index(left) > ballot.index(right)
                                 for i, left in enumerate(order) for right in order[i + 1:])
                loss += Fraction(inversions, len(group) if group_balanced else 1)
        result["".join(order)] = str(loss)
    return result


if __name__ == "__main__":
    panel = [["BAC"] * 4, ["ABC"], ["ACB"]]
    panel_tie = [["BAC"] * 4, ["ABC"]]
    output = {}
    for label, votes in [("divergence", panel), ("tie", panel_tie)]:
        costs = {mode: losses(votes, mode == "group") for mode in ("ballot", "group")}
        winners = {mode: sorted({order[0] for order, cost in values.items()
                                 if Fraction(cost) == min(map(Fraction, values.values()))})
                   for mode, values in costs.items()}
        assert winners["ballot"] == ["B"]
        assert winners["group"] == (["A"] if label == "divergence" else ["A", "B"])
        assert costs["group"] == losses([votes[0] * 3] + votes[1:], True)
        output[label] = dict(groups=votes, losses=costs, winners=winners)
    print(json.dumps(output, indent=2))
