"""Seeded matched trials. Both algorithms see the same sorted masks and reachable set."""
import csv
import itertools
import random
import sys
from census import minimum_cover


def oracle(masks):
    sets = [{b for b in range(10) if mask & (1 << b)} for mask in masks]
    reachable = set().union(*sets)
    for k in range(len(sets) + 1):
        for indexes in itertools.combinations(range(len(sets)), k):
            if set().union(*(sets[i] for i in indexes)) == reachable:
                return list(indexes)


def baseline(masks):
    target = 0
    for mask in masks:
        target |= mask
    picked = []
    while target:
        gains = [(target & m).bit_count() for m in masks]
        i = gains.index(max(gains))
        target &= ~masks[i]
        picked.append(i)
    return picked


def rows():
    rng = random.Random(42137)
    for trial in range(128):
        masks = [rng.getrandbits(10) for _ in range(8)]
        exact, complete = minimum_cover(masks, 100000)
        partial, limited = minimum_cover(masks, 3)
        optimum = oracle(masks)
        assert exact == optimum and complete["status"] == "optimal"
        assert limited["lower_bound"] <= len(optimum) <= len(partial)
        def ids(seq):
            return " ".join(map(str, seq))
        yield [trial, ids(masks), ids(baseline(masks)), ids(optimum), ids(exact), complete["nodes_visited"],
               ids(partial), limited["lower_bound"], limited["status"]]


def write(stream):
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(["trial", "candidate_masks_decimal", "greedy_order", "oracle_ids", "exact_ids",
                  "exact_nodes", "budget3_incumbent_ids", "budget3_lower_bound", "budget3_status"])
    out.writerows(rows())


if __name__ == "__main__":
    write(sys.stdout)
