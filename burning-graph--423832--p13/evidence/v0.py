"""Two nonsinks: a--b has two copies, a--s one, b--s two."""
from itertools import product

stable = set(product(range(3), range(4)))
accepted = set()
for a, b in stable:
    # After the sink burns, either vertex reaching its two internal edges
    # can burn. The survivor then has no internal edges.
    if a >= 2 or b >= 2:
        accepted.add((a, b))
det = 3 * 4 - 2 * 2
print("stable", len(stable), "burned all", len(accepted), "cofactor", det)
assert len(accepted) == det == 8
print("blocked", sorted(stable - accepted))
