"""Black-box conclusions against two independent decision procedures plus certificate fault injection."""
import copy
from collections import deque
import itertools
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check import verify
from engine import analyze
from model import Invalid, read_json, validate


def le(x, y):
    return all(a <= b for a, b in zip(x, y))


def bfs(net):
    first = tuple(net["initial"])
    pending = deque([first])
    visited = {first}
    while pending:
        m = pending.popleft()
        for tr in net["transitions"]:
            pre = tr["pre"]
            if le(pre, m):
                d = tuple(b + c - a for a, b, c in zip(pre, m, tr["post"]))
                if d not in visited:
                    visited.add(d)
                    pending.append(d)
    return visited


def backward(net, target):
    # Basis of upward-closed states that can cover the target.
    basis = {tuple(target)}
    while True:
        if any(le(b, net["initial"]) for b in basis):
            return True
        candidate = set(basis)
        for t in net["transitions"]:
            for b in basis:
                candidate.add(tuple(i + max(0, want - o) for i, o, want in zip(t["pre"], t["post"], b)))
        minimal = {a for a in candidate if not any(b != a and le(b, a) for b in candidate)}
        if minimal == basis:
            return False
        basis = minimal


def gold():
    expected = {"ring": ([True, False, True], [2, 2]),
                "producer": ([True, True], [None]),
                "pipeline": ([True, True], [None, None]),
                "exclusive": ([True, True, False], [1, 1, 1, None, None])}
    for name, (answers, maxima) in expected.items():
        net = read_json(f"examples/{name}.json")
        result = analyze(net, 2000, 140)
        report = verify(net, result)
        assert report["complete"]
        assert [q["status"] == "covered" for q in result["queries"]] == answers
        assert [p["maximum"] for p in result["places"]] == maxima
        assert all((p["status"] == "unbounded") == (maximum is None)
                   for p, maximum in zip(result["places"], maxima))
        if name == "producer":
            assert result["queries"][1]["witness"] is None
        else:
            assert report["traces_replayed"] == sum(answers)
        print(f"gold {name}: {len(result['nodes'])} nodes, {answers}, {report['traces_replayed']} traces replayed")
    net = read_json("examples/fixed-point.json")
    result = analyze(net, 1000, 500)
    verify(net, result)
    n = result["nodes"][10]
    assert [a["ancestor"] for a in n["accelerations"]] == [4, 0, 1]
    assert n["mark"] == ["ω"] * 3 and backward(net, net["targets"][0])
    print("multi-pass acceleration: node 10, raw [1,3,2], ancestors #4, #0, #1, three omega coordinates")


def comparisons():
    r = random.Random(85615)
    bounded_count = unbounded_count = subsets = 0
    for i in range(64):
        dim = 2 + (i % 2)
        allocations = [[x for x in row] for row in itertools.product(range(4), repeat=dim) if sum(row) <= 3]
        init = r.choice(allocations)
        transitions = []
        for j in range(3):
            take = r.choice(allocations)
            put = r.choice([a for a in allocations if sum(a) == sum(take)])
            transitions.append(dict(name=str(j), pre=take, post=put))
        net = dict(places=list("abc"[:dim]), initial=init, transitions=transitions,
                   targets=list(map(list, itertools.product(range(5), repeat=dim))))
        concrete = bfs(net)
        result = analyze(net, 18000, 0)
        verify(net, result)
        assert result["complete"]
        assert all(p["maximum"] == max(s[j] for s in concrete) for j, p in enumerate(result["places"]))
        for q in result["queries"]:
            assert (q["status"] == "covered") == any(le(q["target"], s) for s in concrete)
            bounded_count += 1
    for i in range(48):
        def vector(): return [r.randrange(3), r.randrange(3)]
        net = dict(places=["x","y"], initial=vector(),
                   transitions=[dict(name=str(k), pre=vector(), post=vector()) for k in range(3)],
                   targets=list(map(list, itertools.product(range(4), repeat=2))))
        result = analyze(net, 3000, 0)
        verify(net, result)
        assert result["complete"]
        subsets += any(p["status"] == "unbounded" for p in result["places"])
        for q in result["queries"]:
            assert (q["status"] == "covered") == backward(net, q["target"])
            unbounded_count += 1
    print(f"complete BFS: 64 conservative nets, {bounded_count} targets, all maxima agree")
    print(f"backward antichain: 48 weighted nets ({subsets} with unbounded places), {unbounded_count} targets agree")


def mutations():
    net = read_json("examples/exclusive.json")
    cert = analyze(net, 100, 100)
    def rejected(label, edit):
        bad = copy.deepcopy(cert)
        edit(bad)
        try:
            verify(net, bad)
        except Invalid as exc:
            print(f"reject {label}: {exc}")
        else:
            raise AssertionError(label)
    rejected("sibling ancestor", lambda c: c["nodes"][3]["accelerations"][0].update(ancestor=2))
    rejected("missing enabled edge", lambda c: c["nodes"].pop())
    rejected("unjustified omega", lambda c: c["nodes"][1]["mark"].__setitem__(4, "ω"))
    rejected("wrong raw firing", lambda c: c["nodes"][3]["raw"].__setitem__(3, 9))
    rejected("wrong growth coordinate", lambda c: c["nodes"][3]["accelerations"][0].update(places=[4]))
    rejected("merged exclusive targets", lambda c: c["queries"][2].update(status="covered", node=3))
    rejected("invalid concrete trace", lambda c: c["queries"][0]["witness"]["trace"].insert(0, "make_b"))
    rejected("invented closure", lambda c: c["nodes"][1].update(repeat=0))
    rejected("premature partial", lambda c: (c["nodes"].pop(), c["nodes"][4]["missing"].append("make_b"), c.update(complete=False)))
    rejected("boolean index", lambda c: c["nodes"][3]["accelerations"][0].update(ancestor=True))
    rejected("changed model digest", lambda c: c.update(model_sha256="bad"))


def edges():
    net = read_json("examples/pipeline.json")
    a = analyze(net, 1, 0)
    assert verify(net, a)["open_edges"] == 1
    assert all(q["status"] == "unknown" for q in a["queries"])
    assert all(p["status"] == "unknown" for p in a["places"])
    a = analyze(net, 2, 0)
    assert not a["complete"] and a["places"][0]["status"] == "unbounded"
    verify(net, a)
    for tr, total in (([], 1), ([dict(name="stay", pre=[1], post=[1])], 2)):
        net = dict(places=["p"], initial=[1], targets=[[0],[2]], transitions=tr)
        ans = analyze(net, total, 1)
        assert verify(net, ans)["complete"] and ans["places"][0]["maximum"] == 1
        assert ans["queries"][0]["witness"] == {"trace": [], "final": [1]}
    # Python integer comparison must remain exact beyond IEEE-754 precision.
    net = dict(places=["p"], initial=[2**75], targets=[[2**75+1]], transitions=[])
    assert analyze(net, 1, 0)["queries"][0]["status"] == "uncoverable"
    for field in ("reset","inhibitor","capacity"):
        bad = read_json("examples/invalid-reset.json")
        bad["transitions"][0][field] = bad["transitions"][0].pop("reset")
        try:
            validate(bad)
        except Invalid as e:
            assert field in str(e)
        else:
            raise AssertionError(field)
    for value in (True, -1, 2.5, "ω"):
        net["initial"][0] = value
        try:
            validate(net)
        except Invalid:
            pass
        else:
            raise AssertionError(value)
    print("boundaries: partial budgets 1/2, exact budget completion, deadlock, empty trace, self-loop, large integers, unsupported arcs and non-natural counts")


if __name__ == "__main__":
    gold()
    comparisons()
    mutations()
    edges()
    print("PASS")
