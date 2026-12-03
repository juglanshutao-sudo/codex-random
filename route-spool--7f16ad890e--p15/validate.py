"""Rebuild the bounded exhaustive corpus and verify real CLI failures."""
from copy import deepcopy
from itertools import combinations_with_replacement
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

from oracle import search
from spool import Graph, Invalid, replay, solve


def make_graph(rows, start="a"):
    return {"start": start, "edges": [
        {"id": f"e{i}", "u": u, "v": v, "weight": w} for i, (u, v, w) in enumerate(rows)
    ]}


def connected(raw):
    seen = {raw["start"]}
    while True:
        count = len(seen)
        for edge in raw["edges"]:
            ends = {edge["u"], edge["v"]}
            if seen & ends:
                seen |= ends
        if count == len(seen):
            break
    return all(edge["u"] in seen and edge["v"] in seen for edge in raw["edges"])


def corpus():
    endpoints = list(combinations_with_replacement("abc", 2))
    for size in range(5):
        for edges in combinations_with_replacement(endpoints, size):
            raw = make_graph([(u, v, (2 * i + ord(v)) % 5) for i, (u, v) in enumerate(edges)])
            if connected(raw):
                yield raw
    rng = random.Random(715)
    for _ in range(120):
        nodes = "abcde"[:rng.randint(1, 5)]
        rows = [(nodes[i], rng.choice(nodes[:i]), rng.randrange(7)) for i in range(1, len(nodes))]
        for _ in range(rng.randint(0, 8 - len(rows))):
            rows.append((rng.choice(nodes), rng.choice(nodes), rng.randrange(7)))
        rng.shuffle(rows)
        yield make_graph(rows, rng.choice(nodes))


def rejects(action):
    try:
        action()
    except Invalid as err:
        return str(err)
    raise AssertionError("invalid input accepted")


def main():
    total = 0
    max_states = 0
    for raw in corpus():
        witness = search(raw)
        graph = Graph(raw)
        result = replay(graph, solve(graph))
        assert result["cost"]["total"] == witness["optimal_cost"], raw
        max_states = max(max_states, witness["settled_states"])
        total += 1

    graph = Graph(json.loads(Path("examples/quay.json").read_text()))
    good = solve(graph)
    faults = {}
    for key, value in (("edge", "missing"), ("to", "wrong"), ("repeat", True), ("weight", False)):
        bad = deepcopy(good)
        bad["walk"][0][key] = value
        faults[key] = rejects(lambda: replay(graph, bad))
    bad = deepcopy(good)
    bad["pairs"][0]["cost"] += 1
    faults["pair_cost"] = rejects(lambda: replay(graph, bad))
    bad = deepcopy(good)
    bad["walk"].pop()
    faults["open"] = rejects(lambda: replay(graph, bad))
    # A valid but deliberately nonminimal closed walk with a matching witness.
    raw = make_graph([("a", "b", 2), ("b", "c", 1), ("b", "c", 6), ("c", "d", 2)])
    greedy = {
        "format": "route-spool/1", "start": "a", "odd": list("abcd"),
        "pairs": [{"from": "b", "to": "c", "edges": ["e1"], "cost": 1},
                  {"from": "a", "to": "d", "edges": ["e0","e1","e3"], "cost": 5}],
        "cost": {"base": 11, "extra": 6, "total": 17}, "walk": [],
    }
    variant = Graph(raw)
    here = "a"
    seen = set()
    for edge in ("e0","e1","e3","e3","e1","e1","e2","e0"):
        other, weight = variant.advance(here, edge)
        greedy["walk"].append({"from": here, "to": other, "edge": edge, "weight": weight, "repeat": edge in seen})
        seen.add(edge)
        here = other
    faults["greedy"] = rejects(lambda: replay(variant, greedy))
    assert faults["greedy"] == "walk is not optimal"

    def star(n):
        return make_graph([("a", str(i), i + 1) for i in range(n)])
    tree = Graph(star(20))
    assert replay(tree, solve(tree))["cost"]["total"] == 420
    errors = {}
    invalids = {
        "disconnected": make_graph([("a", "a", 1), ("b", "b", 1)]),
        "unknown_start": make_graph([("c", "d", 1)]),
        "negative": make_graph([("a", "a", -1)]),
        "fraction": make_graph([("a", "b", 1.5)]),
        "boolean": make_graph([("a", "b", True)]),
        "odd_limit": star(22),
        "directed": {**star(2), "directed": True},
        "optional": {"start": "a", "edges": [{"u":"a", "v":"b", "weight":1, "id":"q", "required":False}]},
        "duplicate_id": {"start":"a","edges": [star(1)["edges"][0]] * 2},
    }
    with TemporaryDirectory() as directory:
        dest = Path(directory) / "existing.json"
        dest.write_text("preserve")
        path = Path(directory) / "graph.json"
        for name, data in invalids.items():
            path.write_text(json.dumps(data))
            child = subprocess.run([sys.executable, "-B", "spool.py", "solve", str(path), "-o", str(dest)],
                                   capture_output=True, text=True)
            assert child.returncode == 2 and not child.stdout and dest.read_text() == "preserve", name
            errors[name] = {"exit": child.returncode, "stderr": child.stderr.strip()}
        path.write_text('{"start":"a","start":"b","edges":[]}')
        child = subprocess.run([sys.executable, "-B", "spool.py", "solve", str(path)], capture_output=True, text=True)
        assert child.returncode == 2 and "duplicate JSON key" in child.stderr
        errors["duplicate_key"] = {"exit": child.returncode, "stderr": child.stderr.strip()}
    print(json.dumps({"oracle_equal": total, "largest_settled_state_count": max_states,
                      "max_odd_star_total": 420, "tampering_rejected": faults, "invalid_cli": errors}, indent=2))


if __name__ == "__main__":
    main()
