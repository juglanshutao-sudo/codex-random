"""Offline acceptance experiments. Invoke with -B to keep the tree clean."""
from collections import Counter
from copy import deepcopy
import json
import platform
import sys

from duet import read, replay, run
from netcore import NetError, component_codes, normal_net, pairs, reduce_pair, rulebook


def sample(name):
    return read("examples/" + name + ".json")


def audit(net, arities, free):
    # Independent incidence count from the serialized state; no calls into the validator.
    expect = ["@" + x for x in free]
    for name, kind in net["nodes"].items():
        expect.extend(name + "." + str(i) for i in range(arities[kind] + 1))
    assert Counter(expect) == Counter(p for wire in net["wires"] for p in wire)
    assert sorted(free) == net["free"]
    assert type(net["loops"]) is int and net["loops"] >= 0


def v0():
    book = sample("splice.rules")
    for name, final in [
        ("closed", dict(free=[], nodes={}, wires=[], loops=1)),
        ("open", dict(free=["x","y"], nodes={}, wires=[["@x","@y"]], loops=0)),
    ]:
        trace = run(book, sample(name + ".net"), 1)
        assert trace["final"] == final
        print(name, json.dumps(final, sort_keys=True))


def add_net(a, b):
    nodes, wires = {"add":"Add"}, [["add.2", "@answer"]]
    for size, prefix, target in [(a, "x", "add.0"), (b, "y", "add.1")]:
        for i in range(size):
            cell = prefix + str(i)
            nodes[cell] = "S"
            wires.append([target, cell + ".0"])
            target = cell + ".1"
        nodes[prefix + "z"] = "Z"
        wires.append([target, prefix + "z.0"])
    return dict(nodes=nodes, wires=wires, free=["answer"])


def rejected(func, message):
    try:
        func()
    except NetError as e:
        assert message in str(e), str(e)
    else:
        raise AssertionError(f"expected failure with {message}")


def all_schedules(book, raw):
    sy, table = rulebook(book)
    net = normal_net(raw, sy)
    initial = pairs(net, table)[0]
    a, b = initial
    def path(one, two):
        mid = reduce_pair(net, sy, table, one, 1)
        assert two in pairs(mid, table)[0]
        return reduce_pair(mid, sy, table, two, 2)
    left, right = path(a,b), path(b,a)
    assert left != right and component_codes(left, sy) == component_codes(right, sy)
    ends, lengths = set(), Counter()
    visits = 0
    def walk(n, depth):
        nonlocal visits
        visits += 1
        assert depth <= 7
        audit(n, sy, raw["free"])
        choices, blocked = pairs(n, table)
        assert not blocked
        if not choices:
            ends.add(component_codes(n, sy))
            lengths[depth] += 1
        for pair in choices:
            walk(reduce_pair(n, sy, table, pair, depth + 1), depth + 1)
    walk(net, 0)
    assert len(ends) == 1 and set(lengths) == {6}
    print(f"join: {sum(lengths.values())} complete schedules, {visits} endpoint audits, "
          f"one 6-step normal shape; first two distinct choices commute")


def main():
    print(platform.system(), platform.machine(), platform.python_implementation(), platform.python_version())
    v0()
    if "--v0" in sys.argv:
        return
    book = sample("arithmetic.rules")
    join = sample("join.net")
    for a in range(9):
        for b in range(9):
            for schedule in ("first","last","random"):
                t = run(book, add_net(a,b), 20, schedule, seed=17)
                assert t["summary"]["outputs"] == {"answer":a+b}
                assert t["status"] == "normal" and len(t["events"]) == a+1
    print("243 Peano additions: inputs 0..8 × 0..8 × three schedulers; sum and cost a+1")
    all_schedules(book, join)
    for s in ("first","last","random"):
        fork = run(book, sample("copy-erase.net"), 30, s, seed=91)
        assert fork["status"] == "normal" and fork["summary"]["outputs"] == {"kept":1}
        assert fork["summary"]["nodes"] == 2
    print("copy + erase: 3 schedulers, retained numeral 1, two remaining constructors")
    trace = run(book, join, 3, plan=[["right","c"]])
    assert trace["status"] == "fuel" and trace["events"][0]["pair"] == ["c","right"]
    assert replay(trace) == trace
    resumed = run(book, trace["final"], 40)
    assert resumed["summary"]["outputs"] == {"sum":3} and resumed["status"] == "normal"
    tamper = deepcopy(trace)
    tamper["events"][1]["cut"] = []
    rejected(lambda: replay(tamper), "mismatch at step 2")
    print("3-step manual prefix exported, replayed and resumed; tampered edit rejected at step 2")
    spin = run(sample("spin.rules"), sample("spin.net"), 9)
    assert spin["status"] == "fuel" and len(spin["events"]) == 9
    empty_rules = dict(book, rules=[])
    stuck = run(empty_rules, join, 0)
    assert stuck["status"] == "stuck" and len(stuck["summary"]["blocked"]) == 2
    sy, table = rulebook(book)
    bad = deepcopy(join)
    bad["wires"][0][0] = "left.1"
    rejected(lambda: normal_net(bad, sy), "repeated port")
    bad["wires"][0][0] = "left.3"
    rejected(lambda: normal_net(bad, sy), "unknown port")
    rejected(lambda: normal_net(dict(join, wires=join["wires"][1:]), sy), "unwired")
    duplicate = deepcopy(book)
    duplicate["rules"].append(dict(duplicate["rules"][0], lhs=["Z","Add"]))
    rejected(lambda: rulebook(duplicate), "duplicate unordered")
    bad_rhs = deepcopy(book)
    bad_rhs["rules"][0]["wires"] = [["@L1","@L1"]]
    rejected(lambda: rulebook(bad_rhs), "repeated port")
    asymmetric = dict(symbols={"X":1,"A":0,"B":0}, rules=[
        dict(lhs=["X","X"], nodes={"a":"A","b":"B"},
             wires=[["a.0","@L1"],["b.0","@R1"]])])
    rejected(lambda: rulebook(asymmetric), "symmetric")
    print("distinct fuel/stuck statuses; 6 invalid input cases rejected")
    print("PASS")


if __name__ == "__main__":
    main()
