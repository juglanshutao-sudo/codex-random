"""Can a fixed palette of two names detect a store-on-second regression?"""
from itertools import product

for alphabet in ("ab", "abc"):
    checked, first = 0, None
    for word in product(alphabet, repeat=3):
        x, y, z = word
        left = x != y and z != x
        right = x != y and z == y
        checked += 1
        if first is None and left != right:
            first = "".join(word)
    print(f"alphabet={alphabet} words={checked} first_mismatch={first}")
