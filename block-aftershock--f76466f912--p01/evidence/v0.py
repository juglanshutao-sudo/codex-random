"""Spike: use a graph walk to test the failure before building a precision solver."""
from fractions import Fraction
from itertools import combinations

for name, edges in [
    ("bridge", "AB BC CA DE EF FD AD"),
    ("exchanged", "AB BE CA DE CF FD AD"),
]:
    blocks = edges.split()
    survivors = []
    for lost in range(len(blocks)):
        live = blocks[:lost] + blocks[lost + 1:]
        estimable = 0
        for left, right in combinations("ABCDEF", 2):
            reached = {left}
            for _ in range(5):
                for u, v in live:
                    if u in reached or v in reached:
                        reached.update((u, v))
            estimable += right in reached
        survivors.append(estimable)
    print(name, "estimable pairs after each loss:", survivors)
# Every two-slot block has effective resistance 2 in variance units.
print("A-D bridge intact:", 2)
print("A-D 1,3,3 parallel paths intact:", 1 / (Fraction(1, 2) + 2 * Fraction(1, 6)))
print("A-D two length-three paths after direct block loss:", 1 / (2 * Fraction(1, 6)))
