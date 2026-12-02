"""Enumerate all small 0/1 matrices, then check every bounded labelled degree request."""
import itertools
from copy import deepcopy
from construct import solve
from problem import read
from verify import verify


def margins(rows, cols):
    possible = set()
    for bits in itertools.product(range(2), repeat=rows*cols):
        a = tuple(sum(bits[i*cols:(i+1)*cols]) for i in range(rows))
        b = tuple(sum(bits[j::cols]) for j in range(cols))
        possible.add((a,b))
    return possible


def fixture(a, b):
    return {side:[{"id":str(i), "degree":degree} for i, degree in enumerate(data)]
            for side, data in (("left",a), ("right",b))}


def rejected(fun, *args):
    try:
        fun(*args)
    except ValueError:
        return
    raise AssertionError(f"Unexpected acceptance: {args}")


if __name__ == "__main__":
    tested = realized = 0
    for rows,cols in itertools.product(range(4), repeat=2):
        truth = margins(rows,cols)
        for a in itertools.product(range(cols+1), repeat=rows):
            for b in itertools.product(range(rows+1), repeat=cols):
                case = fixture(a,b)
                proof = solve(case)
                verify(case,proof)
                assert (proof["kind"] == "graph") == ((a,b) in truth)
                tested += 1
                realized += proof["kind"] == "graph"
    print(f"{tested} labelled requests over all shapes 0..3 by 0..3; {realized} realizable")
    case = read("examples/loom.json")
    graph = solve(case)
    reversed_case = {s:list(reversed(nodes)) for s,nodes in case.items()}
    assert solve(reversed_case) == graph
    for pairs in [graph["edges"][:-1], graph["edges"]*2, [["Ghost", "Satin"]], [[]], True]:
        rejected(verify, case, dict(kind="graph", edges=pairs))
    proof = solve(read("examples/bottleneck.json"))
    for change in [dict(k=True), dict(capacity=2), dict(vertices=["Indigo","Indigo"]), dict(demand=6.0)]:
        rejected(verify, read("examples/bottleneck.json"), proof | change)
    alternate = fixture((1,1),(1,1))
    for edges in [[["0","0"],["1","1"]], [["1","0"],["0","1"]]]:
        verify(alternate, dict(kind="graph", edges=edges))
    for bad in [True, None, -1, 1.5]:
        rejected(solve, fixture((bad,), (0,)))
    broken = deepcopy(case)
    broken["left"].append(broken["left"][0])
    rejected(solve, broken)
    too_large = fixture((100,), (100,))
    verify(too_large, solve(too_large))
    print("Forgery, input boundary, stable ties and alternative valid graph checks passed")
