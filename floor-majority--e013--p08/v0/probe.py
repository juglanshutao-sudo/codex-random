"""DSA Tutorial 3 multiple-tie worksheet; check the pivotal subproblem only."""
from collections import defaultdict

rows = {"10": [2, 3, 5, 4, 5], "30": [3, 4, 4, 5, 6], "60": [4, 2, 6, 6, 3]}


def probe(field, threshold):
    buckets = defaultdict(list)
    for bib in field:
        votes = [rank for rank in rows[bib] if rank <= threshold]
        print(f"t={threshold} bib={bib} marks={votes} n={len(votes)} sum={sum(votes)}")
        buckets[-len(votes), sum(votes)].append(bib)
    order = []
    for key in sorted(buckets):
        tied = buckets[key]
        if len(tied) == 1:
            order.extend(tied)
        else:
            order.extend(probe(tied, threshold + 1))
    return order


if __name__ == "__main__":
    order = probe(list(rows), 4)
    print("positions 4-6:", *order)
    assert order == ["10", "60", "30"]
