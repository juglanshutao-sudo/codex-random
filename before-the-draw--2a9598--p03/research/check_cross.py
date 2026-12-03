"""Author's second implementation for the four-seat census. Uses no project imports."""
import argparse
import csv
import json
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import permutations, product
from pathlib import Path

SEATS = range(4)
ORDERS = list(permutations(SEATS))
# At each of at most 4 exhaustion events, a previous integer stock is divided by
# a rate from 1 to 4. 12 is a multiple of every possible rate.
TICKS = 12 ** 4


@lru_cache(maxsize=None)
def extensions(prerequisites):
    """How many queue orders can lead to the specified final assignment?"""
    ways = [0] * 16
    ways[0] = 1
    for used in range(15):
        for agent in SEATS:
            if used & (1 << agent) == 0 and prerequisites[agent] & ~used == 0:
                ways[used | (1 << agent)] += ways[used]
    return ways[-1]


def r_counts(profile):
    counts = [[0] * 4 for _ in SEATS]
    for seats_by_person in ORDERS:
        owners = [seats_by_person.index(s) for s in SEATS]
        requirements = []
        for i, seat in enumerate(seats_by_person):
            better = profile[i][:profile[i].index(seat)]
            requirements.append(sum(1 << owners[s] for s in better))
        multiplicity = extensions(tuple(requirements))
        for i, s in enumerate(seats_by_person):
            counts[i][s] += multiplicity
    if not all(sum(row) == 24 for row in counts):
        raise ArithmeticError("RSD mass")
    return counts


def exhaustion_times(profile):
    stock = [TICKS] * 4
    end = [0] * 4
    t = 0
    while t < TICKS:
        choices = [next(s for s in r if stock[s]) for r in profile]
        rates = Counter(choices)
        if any(stock[s] % k for s, k in rates.items()):
            raise ArithmeticError("insufficient integer time scale")
        dt = min(stock[s] // k for s, k in rates.items())
        t += dt
        for s, speed in rates.items():
            stock[s] -= speed * dt
            if stock[s] == 0:
                end[s] = t
    return end


def has_cycle(profile, shares):
    # Each positive holding must come BEFORE all objects the owner prefers in
    # some topological order, exactly when the improving-trade graph is acyclic.
    before = [0] * 4
    for i, rank in enumerate(profile):
        for k, s in enumerate(rank):
            if shares[i][s]:
                for better in rank[:k]:
                    before[better] |= 1 << s
    return extensions(tuple(before)) == 0


def check(path):
    by_case = Counter()
    number = 0
    with path.open(newline="", encoding="utf-8") as file:
        records = csv.DictReader(file)
        for suffix in product(ORDERS, repeat=3):
            profile = (ORDERS[0],) + suffix
            case = next(records)
            label = " ".join("".join("ABCD"[s] for s in r) for r in profile)
            rsd = r_counts(profile)
            end = exhaustion_times(profile)
            signs = []
            deltas = []
            for i, rank in enumerate(profile):
                agent_deltas = []
                for k in range(1, 5):
                    top = rank[:k]
                    # PS eating is unit speed. A person only leaves her top k
                    # once ALL those objects are exhausted.
                    diff = max(end[s] for s in top)*24 - sum(rsd[i][s] for s in top)*TICKS
                    signs.append((diff > 0) - (diff < 0))
                    agent_deltas.append(str(Fraction(diff, 24*TICKS)))
                deltas.append(" ".join(agent_deltas))
            pos, neg = signs.count(1), signs.count(-1)
            relation = {(True, True): "incomparable", (False, False): "equal",
                        (True, False): "ps_dominates", (False, True): "rsd_dominates"}[bool(pos), bool(neg)]
            cycle = int(has_cycle(profile, rsd))
            expected = [label, str(cycle), relation, str(pos), str(neg), "|".join(deltas)]
            actual = [case[c] for c in ("rankings","rsd_cycle","relation","positive_cutoffs","negative_cutoffs","ps_minus_rsd")]
            if actual != expected:
                raise ValueError((expected, actual))
            by_case[(cycle, relation)] += 1
            number += 1
        if next(records, None) is not None:
            raise ValueError("unexpected extra preference row")
    print(f"Matched {number} profiles, including {number*16} own-ranking cutoffs.")
    print(json.dumps({str(k): v for k, v in sorted(by_case.items())}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles", type=Path)
    check(parser.parse_args().profiles)
