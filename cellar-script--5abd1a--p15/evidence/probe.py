"""V0 experiment: independent table of the forward relation on four-bit words."""
from itertools import product

states = list(product(range(16), repeat=2))
table = {(a, b): (b, (a + b) % 16) for a, b in states}
assert len(set(table.values())) == len(states)
for original, (x, y) in table.items():
    assert ((y - x) % 16, x) == original
print("word_bits=4 input_pairs=256 unique_outputs=256 recovered=256")
