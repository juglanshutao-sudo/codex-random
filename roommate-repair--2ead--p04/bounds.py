"""Independently certify lower bounds using disjoint, internally preferred blocks."""
from itertools import combinations
import argparse
import json
from pathlib import Path
from repair import validate_profile, read_json


def pairings(people):
    if not people:
        yield {}
        return
    a, *others = people
    for i, b in enumerate(others):
        for rest in pairings(others[:i] + others[i + 1:]):
            yield {**rest, a: b, b: a}


def internal_obstruction(profile, block):
    members = set(block)
    for name in block:
        if set(profile[name][:len(block) - 1]) != members - {name}:
            return False
    return all(any(b != matching[a] and
                   profile[a].index(b) < profile[a].index(matching[a]) and
                   profile[b].index(a) < profile[b].index(matching[b])
                   for a, b in combinations(block, 2)) for matching in pairings(block))


def lower_bound(profile):
    # An untouched block must pair internally: a positive even number of outsiders'
    # partners would leave two members preferring each other to their outside partners.
    people = tuple(profile)
    blocks = [b for n in range(4, len(people)+1, 2)
              for b in combinations(people, n) if internal_obstruction(profile, b)]
    best = {frozenset(): []}
    for block in blocks:
        for used, chosen in list(best.items()):
            if used.isdisjoint(block):
                full = used.union(block)
                if len(best.get(full, [])) < len(chosen) + 1:
                    best[full] = chosen + [block]
    return max(best.values(), key=len)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile")
    args = parser.parse_args()
    try:
        profile = validate_profile(read_json(args.profile))
        blocks = lower_bound(profile)
        print(json.dumps(dict(lower_bound=len(blocks), disjoint_obstructions=blocks), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")
