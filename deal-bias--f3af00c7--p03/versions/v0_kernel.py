"""Minimal packet/merge example; deliberately no main-experiment comparisons."""
from itertools import combinations
from math import comb

deck = "12345"
word = "RLRRL"  # two draws from the first packet "12"
first, second = iter(deck[:2]), iter(deck[2:])
forward = "".join(next(first) if side == "L" else next(second) for side in word)
inverse = "".join(deck[i] for side in "LR" for i, tag in enumerate(word) if tag == side)
print(f"deck={deck} word={word} forward={forward} inverse={inverse}")
assert forward == "31452" and inverse == "25134"
for cut in range(6):
    layer = list(combinations(range(5), cut))
    assert len(layer) == comb(5, cut)
    print(f"cut={cut} paths={len(layer)}")
