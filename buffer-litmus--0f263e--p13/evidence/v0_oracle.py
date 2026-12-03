"""Small independent oracle: impose partial-order constraints on four global events."""
from itertools import permutations
for name, edges in (("SC", [("x", "a"), ("y", "b")]), ("TSO", []),
                    ("one fence", [("x", "a")]), ("both fences", [("x", "a"), ("y", "b")])):
    out = set()
    for order in permutations("xayb"):
        if all(order.index(i) < order.index(j) for i, j in edges):
            out.add((int(order.index("y") < order.index("a")), int(order.index("x") < order.index("b"))))
    print(name, sorted(out))
    assert ((0,0) in out) == (name in ("TSO","one fence"))
