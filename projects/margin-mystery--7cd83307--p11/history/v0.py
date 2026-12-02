"""Check the interview budget using ONLY comparative testimony."""
from functools import cache
from itertools import combinations, permutations
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json


def trial(n):
    orders = list(permutations(range(n)))
    pairs = list(combinations(range(n), 2))
    masks = [sum(1 << i for i, p in enumerate(orders) if p.index(a) < p.index(b))
             for a, b in pairs]
    leaves = Counter()

    @cache
    def solve(worlds, level):
        if worlds.bit_count() == 1:
            return True
        if worlds.bit_count() > 2 ** level:
            return False
        for mask in sorted(masks, key=lambda m: abs(2 * (worlds & m).bit_count() - worlds.bit_count())):
            left, right = worlds & mask, worlds & ~mask
            if left and right and solve(left, level - 1) and solve(right, level - 1):
                return mask
        return False

    def visit(worlds, remaining, used):
        if worlds.bit_count() == 1:
            leaves[used] += 1
            return
        mask = solve(worlds, remaining)
        assert type(mask) is int
        visit(worlds & mask, remaining - 1, used + 1)
        visit(worlds & ~mask, remaining - 1, used + 1)

    budget = (len(orders) - 1).bit_length()
    all_worlds = (1 << len(orders)) - 1
    assert solve(all_worlds, budget - 1) is False
    visit(all_worlds, budget, 0)
    assert sum(leaves.values()) == len(orders)
    return dict(folios=n, orders=len(orders), budget=budget, interviews=dict(sorted(leaves.items())))


if __name__ == "__main__":
    print(json.dumps(dict(source_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                          trials=[trial(4), trial(5)]), indent=2))
