"""Compare search with a complete Cartesian-state relation and distance relaxation."""

from itertools import product
import random
import unittest

from tokenreach.model import Invalid, Net
from tokenreach.search import explore
from tokenreach.replay import verify


def finite_oracle(model):
    places = model["places"]
    universe = product(*(range(model["capacity"][p] + 1) for p in places))
    relation = {}
    for state in universe:
        edges = set()
        for transition in model["transitions"]:
            leftover = [n - transition["take"].get(p, 0) for p, n in zip(places, state)]
            dest = tuple(n + transition["put"].get(p, 0) for p, n in zip(places, leftover))
            if min(leftover) >= 0 and all(n <= model["capacity"][p] for p, n in zip(places, dest)):
                edges.add((transition["id"], dest))
        relation[state] = edges
    start = tuple(model["initial"].get(p, 0) for p in places)
    dist = {start: 0}
    for _ in range(len(relation)):
        prev = dist.copy()
        for state, depth in prev.items():
            for _, successor in relation[state]:
                dist[successor] = min(depth + 1, dist.get(successor, depth + 1))
        if prev == dist:
            break
    return dist, relation


def random_model(seed):
    rng = random.Random(seed)
    places = ["a", "b", "c"]
    capacity = {p: rng.randrange(1, 4) for p in places}
    initial = {p: rng.randrange(capacity[p] + 1) for p in places}
    transitions = []
    for i in range(6):
        rule = {"id": str(i)}
        for key in ("take", "put"):
            rule[key] = {p: rng.randrange(1, 3) for p in places if rng.random() < 0.35}
        transitions.append(rule)
    return {"places": places, "capacity": capacity, "initial": initial, "transitions": transitions}


class OracleTests(unittest.TestCase):
    def test_72_finite_relations_and_budgeted_runs(self):
        for seed in range(72):
            with self.subTest(seed=seed):
                model = random_model(seed)
                distances, relation = finite_oracle(model)
                target = max(distances, key=distances.get)
                target_map = dict(zip(model["places"], target))
                dead = [d for s, d in distances.items() if not relation[s]]
                for states, depth in [(1000, None), (5, 2)]:
                    report = explore(Net.load(model), target=target_map, max_states=states, max_depth=depth)
                    nodes = [tuple(n["marking"]) for n in report["nodes"]]
                    included = set(nodes)
                    labels = {(nodes[e["from"]], e["via"], nodes[e["to"]]) for e in report["edges"]}
                    expected = {(s, t, d) for s in included for t, d in relation[s] if d in included}
                    self.assertEqual(labels, expected)
                    self.assertEqual(report["complete"], included == distances.keys())
                    self.assertEqual([n["depth"] for n in report["nodes"]], [distances[s] for s in nodes])
                    for n, s in zip(report["nodes"], nodes):
                        self.assertEqual(n["enabled_count"], len(relation[s]))
                        self.assertEqual(n["deadlock"], not relation[s])
                    for kind, reachable, shortest in [
                        ("target", target in included, distances[target]),
                        ("deadlock", any(not relation[s] for s in included), min(dead, default=None)),
                    ]:
                        result = report[kind]
                        self.assertEqual(result["verdict"], "found" if reachable else
                                         ("absent" if report["complete"] else "unknown"))
                        if reachable:
                            self.assertEqual(len(result["witness"]["steps"]), shortest)

    def test_exact_limit_still_closed_with_self_loop_and_parallel_edges(self):
        model = {"places": ["p"], "initial": {}, "transitions": [
            {"id": name, "take": {}, "put": {}} for name in ["x", "y"]]}
        report = explore(Net.load(model), target={"p": 1}, max_depth=0, max_states=1)
        self.assertTrue(report["complete"])
        self.assertEqual(len(report["edges"]), 2)
        self.assertEqual(report["deadlock"]["verdict"], "absent")
        self.assertEqual(report["target"]["verdict"], "absent")

    def test_empty_trace_and_invalid_claim(self):
        model = {"places": ["p"], "initial": {}, "transitions": []}
        report = explore(Net.load(model), target={}, max_depth=0, max_states=1)
        witness = report["deadlock"]["witness"]
        self.assertEqual(witness, {"steps": [], "markings": [[0]]})
        self.assertEqual(witness, report["target"]["witness"])
        with self.assertRaises(Invalid):
            verify(model, {"steps": [], "markings": [[False]]}, "deadlock")
        with self.assertRaises(Invalid):
            verify(model, witness, "target", (1,))

    def test_invalid_and_zero_capacity_inputs(self):
        model = {"places": ["p"], "capacity": {"p": 0}, "initial": {}, "transitions": []}
        self.assertTrue(explore(Net.load(model))["nodes"][0]["deadlock"])
        for replacement in [{"places": ["p", "p"]}, {"capacity": {"p": False}},
                            {"initial": {"p": 1}}, {"initial": {"q": 0}},
                            {"transitions": [{"id": "x", "take": {"p": 0}, "put": {}}]}]:
            with self.subTest(replacement=replacement), self.assertRaises(Invalid):
                Net.load(model | replacement)
