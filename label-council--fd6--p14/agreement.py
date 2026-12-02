"""Compare pairwise agreement with shuffled labels on the same overlap."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json

from council import load


def expected_matches(labels):
    left = Counter(a for a,b in labels)
    right = Counter(b for a,b in labels)
    return sum(n * right[k] for k,n in left.items()) / len(labels)


def pair_rows(data, min_overlap=2):
    if min_overlap < 1:
        raise ValueError("minimum overlap must be positive")
    pairs = defaultdict(list)
    for item, votes in data["votes"].items():
        for left, right in combinations(sorted(votes), 2):
            pairs[left,right].append((item,votes[left],votes[right]))
    rows = []
    for (left,right), shared in pairs.items():
        if len(shared) < min_overlap:
            continue
        labels = [(a,b) for _,a,b in shared]
        agree = sum(a==b for a,b in labels)
        expected = expected_matches(labels)
        anchored = defaultdict(list)
        for item,a,b in shared:
            if item in data["anchors"]:
                anchored[data["anchors"][item]].append((a,b))
        # A one-item class has only one permutation and cannot diagnose
        # residual agreement. Use identical support for observed and expected.
        groups = [labels for labels in anchored.values() if len(labels)>=2]
        rows.append(dict(workers=[left,right], joint_items=len(shared), agreements=agree,
                         expected_independent_agreements=expected,
                         excess_fraction=(agree-expected)/len(shared),
                         anchor_supported=sum(map(len,groups)),
                         anchor_agreements=sum(a==b for group in groups for a,b in group),
                         anchor_expected_within_class=sum(map(expected_matches,groups))))
    return sorted(rows,key=lambda r:(-r["excess_fraction"],-r["joint_items"],r["workers"]))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("snapshot")
    cli.add_argument("--min-overlap",type=int,default=2)
    args=cli.parse_args()
    try:
        data,_=load(args.snapshot)
        print(json.dumps(pair_rows(data,args.min_overlap),indent=2))
    except (OSError,ValueError) as exc:
        cli.error(str(exc))
