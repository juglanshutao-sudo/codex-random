"""Compare chain cost for adjacent swap + cyclic rotation on small boards."""
from math import factorial
from core import Budget, construct
from audit import verify

print("n,order,nontrivial_generators_by_level,word_nodes,construction_ticks,verification_ticks")
for n in (4, 6, 8, 10, 12, 16):
    points = list(range(n))
    moves = {"rotate": tuple(points[1:] + [0]), "swap": tuple([1, 0] + points[2:])}
    build, check = Budget(500000), Budget(500000)
    chain = construct(points, moves, build)
    _, _, order = verify(points, moves, chain, check)
    assert order == factorial(n)
    counts = "/".join(str(len(layer["gens"])) for layer in chain["levels"])
    print(f"{n},{order},{counts},{len(chain['words'])},{500000-build.left},{500000-check.left}")
