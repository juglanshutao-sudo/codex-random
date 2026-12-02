import copy
import heapq
import itertools
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from bar_loader import Session, plan, read_session


def exact_graph(rack, targets, start, threshold, policy):
    """Dijkstra over physical push/pop and attempt-accept operations; all masses are integer units."""
    grouped = defaultdict(set)
    plates = tuple(mass for mass, n in rack.items() for _ in range(n))

    def assemble(plates):
        return tuple(p for p in plates if p > threshold) + (0,) + tuple(p for p in plates if p <= threshold)

    for n in range(len(plates) + 1):
        for chosen in itertools.combinations(plates, n):
            grouped[sum(chosen)].add(tuple(sorted(chosen, reverse=True)))
    if any(t not in grouped for t in targets):
        return None

    edges = defaultdict(set)
    legal = {}
    for total, choices in grouped.items():
        legal[total] = set()
        for seq in choices:
            stack = assemble(seq)
            for i, val in enumerate(stack):
                edges[stack[:i]].add((stack[:i+1], val))
                edges[stack[:i+1]].add((stack[:i], val))
            if policy == "fewest-plates" and len(seq) > min(map(len, choices)):
                continue
            if policy == "heaviest-first" and seq != max(choices):
                continue
            legal[total].add(stack)
    initial = (0, assemble(start))
    todo = [((0, 0), initial)]
    distance = {initial: (0, 0)}
    while todo:
        cost, node = heapq.heappop(todo)
        if distance[node] != cost:
            continue
        attempt, stack = node
        if attempt == len(targets):
            return cost
        neighbors = [((attempt, other), (cost[0] + int(val != 0), cost[1] + int(val == 0)))
                     for other, val in edges[stack]]
        if stack in legal[targets[attempt]]:
            neighbors.append(((attempt + 1, stack), cost))
        for dest, new_cost in neighbors:
            if dest not in distance or new_cost < distance[dest]:
                distance[dest] = new_cost
                heapq.heappush(todo, (new_cost, dest))
    raise AssertionError("disconnected sleeve graph")


def replay(report, session):
    """Reconstruct both sides one action at a time, check rack conservation and operator totals."""
    left = list(report["initial_sleeve"])
    right = left.copy()
    stock = Counter({str(Decimal(m) / 1000): n for m, n in session.inventory.items()})
    rack = stock.copy()
    rack.subtract(x for x in left if x != "collar")
    collar_on_rack = 0
    plate_moves = collar_moves = 0
    for goal, attempt in zip(session.targets, report["attempts"], strict=True):
        for action in attempt["actions_both_sides"]:
            item = action["item"]
            adding = action["operation"] == "add"
            assert adding or action["operation"] == "remove"
            for side in (left, right):
                if adding:
                    side.append(item)
                else:
                    assert side.pop() == item
            if item == "collar":
                collar_moves += 1
                collar_on_rack += -1 if adding else 1
                assert 0 <= collar_on_rack <= 1
            else:
                plate_moves += 1
                rack[item] += -1 if adding else 1
                assert 0 <= rack[item] <= stock[item]
        assert attempt["left"] == left == right == attempt["right"]
        assert left.count("collar") == 1
        plates = [Decimal(p) for p in left if p != "collar"]
        assert plates == sorted(plates, reverse=True)
        split = left.index("collar")
        assert all(Decimal(p) * 1000 > session.outside_max for p in left[:split])
        assert all(Decimal(p) * 1000 <= session.outside_max for p in left[split+1:])
        assert session.bar + 2 * session.collar + 2000 * sum(plates) == goal
        assert Decimal(attempt["target"]) * 1000 == goal
        assert attempt["spare_pairs"] == dict(rack)
    assert (plate_moves, collar_moves) == (report["plate_pair_moves"], report["collar_pair_moves"])
    assert report["individual_plate_moves"] == 2 * plate_moves


class BarLoaderTests(unittest.TestCase):
    def test_independent_graph_oracle_and_replay(self):
        rng = random.Random(307)
        for case in range(225):
            rack = {v: rng.randrange(3) for v in (5, 3, 2)}
            threshold = rng.choice([0, 2, 3, 5])
            policy = ["free-choice", "heaviest-first", "fewest-plates"][case % 3]
            pool = [v for v, n in rack.items() for _ in range(n)]
            start = tuple(v for v in pool if rng.randrange(2))
            goals = [sum(v for v in pool if rng.randrange(2)) for _ in range(4)]
            if case % 9 == 0:
                goals[1] = sum(pool) + 1
            if case % 7 == 0:
                goals[1] = goals[0]
            data = {"unit": "lb", "bar": 45, "collar_each": 1, "outside_max": threshold,
                    "start": list(start), "policy": policy, "targets": [47 + 2*t for t in goals],
                    "inventory": [{"plate": v, "pairs": n} for v, n in rack.items()]}
            session = Session.parse(data)
            with self.subTest(case=case):
                oracle = exact_graph(rack, goals, start, threshold, policy)
                report = plan(session)
                if oracle is None:
                    self.assertEqual(report["status"], "infeasible")
                else:
                    self.assertEqual((report["plate_pair_moves"], report["collar_pair_moves"]), oracle)
                    replay(report, session)

    def test_published_chart_and_outside_change_plates(self):
        session = read_session("examples/chart.json")
        for threshold, collars in [(0, 8), (2000, 2)]:
            session.outside_max = threshold
            result = plan(session)
            replay(result, session)
            self.assertEqual(result["plate_pair_moves"], 7)
            self.assertEqual(result["collar_pair_moves"], collars)
            targets = [["15", v, "collar"] for v in ["0.5", "1", "2", "2.5", "2.5"]]
            if threshold:
                for s in targets[:3]:
                    s[1], s[2] = s[2], s[1]
            self.assertEqual([a["left"] for a in result["attempts"]], targets)
            self.assertEqual(result["attempts"][-1]["actions_both_sides"], [])

    def test_foresight_and_policies(self):
        session = read_session("examples/lookahead.json")
        for policy, expected in [("free-choice", 4), ("fewest-plates", 5), ("heaviest-first", 5)]:
            session.policy = policy
            report = plan(session)
            self.assertEqual(report["plate_pair_moves"], expected)
            replay(report, session)

    def test_exact_decimals_and_unreachable(self):
        data = {"unit":"lb", "bar":"0.1", "collar_each":"0.005", "targets":["0.112","0.110"],
                "inventory":[{"plate":"0.001", "pairs":1}]}
        session = Session.parse(data)
        replay(plan(session), session)
        data["targets"] = ["0","0.111","0.113"]
        gaps = plan(Session.parse(data))["unreachable"]
        self.assertEqual([(p["below"], p["above"]) for p in gaps],
                         [(None,"0.11"), ("0.11","0.112"), ("0.112",None)])

    def test_empty_inventory_clips_initial_repeat(self):
        data = {"unit":"kg","bar":15,"collar_each":0,"inventory":[],"targets":[15,15]}
        session = Session.parse(data)
        r = plan(session)
        self.assertEqual((r["plate_pair_moves"], r["collar_pair_moves"]), (0,0))
        replay(r, session)

    def test_reject_bad_input(self):
        base = {"unit":"kg", "bar":20, "collar_each":2.5, "inventory":[], "targets":[20]}
        base["collar_each"] = "2.5"
        failures = [{"unit":"lbs"}, {"unit":"KG"}, {"bar":False}, {"bar":0}, {"bar":"1e2"},
                    {"bar":"1 kg"}, {"collar_each":"0.0001"}, {"targets":[]},
                    {"target":[25]}, {"outside_max":"-1"}, {"policy":"whatever"}, {"start":[25]},
                    {"inventory":[{"plate":5,"pairs":True}]},
                    {"inventory":[{"plate":5,"pairs":1},{"plate":"5.0","pairs":1}]},
                    {"inventory":[{"plate":5,"pairs":-1}]}, {"inventory":[{"plate":0,"pairs":1}]},
                    {"inventory":[{"plate":v,"pairs":4} for v in range(1,10)]},
                    {"inventory":[{"plate":1,"pairs":1},{"plate":2,"pairs":1}],"start":[1,2]}]
        for change in failures:
            with self.subTest(change=change), self.assertRaises(ValueError):
                Session.parse(dict(base, **change))

    def test_cli_reopen_export_and_errors(self):
        cmd = [sys.executable, "-B", "bar_loader.py"]
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "plan.json"
            with f.open("w") as out:
                subprocess.run(cmd + ["examples/chart.json","--json"], stdout=out, check=True)
            replay(json.loads(f.read_text()), read_session("examples/chart.json"))
            for text in ['{"unit":"kg","unit":"lb"}', '{"bad": NaN}', '{', '[]']:
                f.write_text(text)
                p = subprocess.run(cmd+[str(f)], capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertNotIn("Traceback", p.stderr)
        p = subprocess.run(cmd+["examples/short-rack.json","--json"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout)["unreachable"][0]["above"], "65")


if __name__ == "__main__":
    unittest.main()
