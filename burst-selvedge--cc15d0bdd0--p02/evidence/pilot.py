"""Limited V0 oracle. This intentionally does not import the V1 implementation."""
from itertools import product

book = [sum(b << i for i, b in enumerate(bits))
        for bits in product((0, 1), repeat=8)
        if sum(bits) % 2 == 0
        and all(sum(bits[j-1] for j in range(1, 8) if j & check) % 2 == 0
                for check in (1, 2, 4))]
state = []
for received in range(256):
    near = [w for w in book if (w ^ received).bit_count() <= 1]
    state.append("R" if not near else "G" if near == [0] else "B")

print("width d1 d2 d4 d8")
for width in range(2, 12):
    totals = []
    for depth in (1, 2, 4, 8):
        bad = 0
        for start in range(257 - width):
            masks = [0] * 32
            for t in range(start, start + width):
                block, p = divmod(t, 8 * depth)
                col, row = divmod(p, depth)
                masks[block*depth+row] |= 1 << col
            returned = {state[v] for v in masks}
            bad += "R" not in returned and "B" in returned
        totals.append(bad)
    print(width, *totals)
