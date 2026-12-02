"""Small independent feasibility probe: compare weighted paths with a state count."""
from itertools import product

weights = (2, 3, 1)
full = (1 << len(weights)) - 1
states = {0: 1}
for draws in range(7):
    complete_paths = sum(
        1 for path in product((0, 0, 1, 1, 1, 2), repeat=draws)
        if set(path) == {0, 1, 2}
    )
    assert complete_paths == states.get(full, 0)
    assert sum(states.values()) == sum(weights) ** draws
    print(draws, complete_paths, sum(states.values()))
    following = {}
    for seen, paths in states.items():
        for card, weight in enumerate(weights):
            new_seen = seen | (1 << card)
            following[new_seen] = following.get(new_seen, 0) + paths * weight
    states = following
