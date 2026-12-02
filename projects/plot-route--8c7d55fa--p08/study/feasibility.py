"""Small preregistration enumeration, no project code imports."""
from itertools import permutations, product
from math import dist

# First pen draws two upright strokes; accent is locked at the left edge.
layers = [
    [("left", [(5, 5), (5, 6)], True), ("right", [(9, 5), (9, 6)], False)],
    [("accent", [(0, 6), (1, 6)], True)],
]
start = (6, 5)


def routes(layer):
    for seq in permutations(layer):
        for flips in product(*[(False,) if x[2] else (False, True) for x in seq]):
            yield [(s[0], s[1][::-1] if rev else s[1]) for s, rev in zip(seq, flips)]


def cost(seq, at):
    return sum(dist(a, b[1][0]) for a, b in zip([at] + [x[1][-1] for x in seq], seq))


if __name__ == "__main__":
    a, b = [list(routes(layer)) for layer in layers]
    local = min(a, key=lambda seq: cost(seq, start)) + b[0]
    optimum = min((x + y for x, y in product(a, b)), key=lambda seq: cost(seq, start))
    print("legal combinations:", len(a) * len(b))
    for name, seq in [("layer-local then continue", local), ("batch optimum", optimum)]:
        print(name, [x[0] for x in seq], round(cost(seq, start), 6))
    assert cost(optimum, start) < cost(local, start)
