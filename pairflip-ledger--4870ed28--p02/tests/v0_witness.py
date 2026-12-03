"""Count extremal scores by walking labelled assignments, independent of the DP."""
from collections import Counter
from itertools import combinations, product
import json


def literal_counts(pairs):
    paired = Counter()
    for sides in product((0, 1), repeat=len(pairs)):
        paired[sum(row[side] - row[1-side] for side, row in zip(sides, pairs))] += 1
    pool = [value for row in pairs for value in row]
    balanced = Counter(
        2 * sum(pool[i] for i in selected) - sum(pool)
        for selected in combinations(range(len(pool)), len(pairs))
    )
    return paired, balanced


if __name__ == "__main__":
    paired, balanced = literal_counts([(0, 1)] * 7)
    certificate = {
        name: {"total": sum(hist.values()), "at_least_five": sum(
            count for score, count in hist.items() if abs(score) >= 5
        ), "score_counts": dict(sorted(hist.items()))}
        for name, hist in (("paired", paired), ("balanced", balanced))
    }
    assert certificate["paired"]["at_least_five"] == 16
    assert certificate["balanced"]["at_least_five"] == 100
    print(json.dumps(certificate, indent=2))
