"""Exhaust all ordered 2-by-2 candidate graphs with up to five keys."""
from itertools import product
import json


def brute(pairs):
    return any(len(set(slots)) == len(pairs) for slots in product(*pairs))


def kick(pairs):
    occupied = {}
    for key, (left, right) in enumerate(pairs):
        slot = left if left not in occupied else right
        if slot in occupied:
            key, occupied[left] = occupied[left], key
            slot = pairs[key][1]
            if slot in occupied:
                return False
        occupied[slot] = key
    assert set(occupied.values()) == set(range(len(pairs)))
    assert all(slot in pairs[key] for slot, key in occupied.items())
    return True


def main():
    choices = list(product(range(2), range(2, 4)))
    counts = dict(completed=0, feasible_stop=0, impossible=0)
    first = {}
    for size in range(6):
        for pairs in product(choices, repeat=size):
            feasible = brute(pairs)
            done = kick(pairs)
            assert not done or feasible
            label = "completed" if done else "feasible_stop" if feasible else "impossible"
            counts[label] += 1
            first.setdefault(label, [[left, right - 2] for left, right in pairs])
    print(json.dumps({"width": 2, "budget": 1, "counts": counts,
                      "first_local_pairs": first}, indent=2))


if __name__ == "__main__":
    main()
