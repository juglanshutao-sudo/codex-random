"""Exhaustive deterministic response oracle and boundary checks. Uses only stdlib."""
import itertools
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from arena import FormatError, Vertex, parse_game, read_json
from solver import solve
from verify import verify

BASE = Path(__file__).resolve().parent


def profiles(graph, player):
    owned = [v for v in graph if graph[v].owner == player]
    return [dict(zip(owned, choices)) for choices in itertools.product(*(graph[v].edges for v in owned))]


def orbit_winner(graph, moves, start):
    path = []
    while start not in path:
        path.append(start)
        start = moves[start]
    return max(graph[v].priority for v in path[path.index(start):]) % 2


def oracle(graph):
    even = set()
    for policy in profiles(graph, 0):
        safe = set(graph)
        for counter in profiles(graph, 1):
            moves = {**policy, **counter}
            safe = {v for v in safe if orbit_winner(graph, moves, v) == 0}
        even.update(safe)
    return {v: int(v not in even) for v in graph}


def oracle_verify(graph, cert):
    # Independent all-profile replay, including region closure along every edge.
    for v, node in graph.items():
        choices = [cert["move"][v]] if v in cert["move"] else node.edges
        if any(cert["winner"][w] != cert["winner"][v] for w in choices):
            return False
    for player in (0, 1):
        region = [v for v in graph if cert["winner"][v] == player]
        for counter in profiles(graph, 1 - player):
            moves = {**cert["move"], **counter}
            for v in region:
                if orbit_winner(graph, moves, v) != player:
                    return False
    return True


def two_vertex_games():
    ids = ("a", "b")
    edge_sets = (("a",), ("b",), ids)
    for edges in itertools.product(edge_sets, repeat=2):
        for owners in itertools.product(range(2), repeat=2):
            for colors in itertools.product(range(3), repeat=2):
                yield {v: Vertex(owners[i], colors[i], edges[i]) for i, v in enumerate(ids)}


class Games(unittest.TestCase):
    def check_solution(self, graph):
        cert = solve(graph)
        self.assertEqual(cert["winner"], oracle(graph), graph)
        self.assertTrue(verify(graph, cert)["valid"], graph)
        self.assertTrue(oracle_verify(graph, cert), graph)

    def test_exhaustive_winners_and_all_candidate_certificates(self):
        games = candidates = 0
        for graph in two_vertex_games():
            self.check_solution(graph)
            games += 1
            for labels in itertools.product((0, 1), repeat=2):
                winners = dict(zip(graph, labels))
                controlled = [v for v in graph if graph[v].owner == winners[v]]
                for targets in itertools.product(*(graph[v].edges for v in controlled)):
                    cert = {"convention":"max-even", "winner":winners, "move":dict(zip(controlled, targets))}
                    expected = oracle_verify(graph, cert)
                    report = verify(graph, cert)
                    self.assertEqual(report["valid"], expected, (graph, cert))
                    if report.get("reason") == "bad-cycle":
                        cycle = report["cycle"]
                        self.assertEqual(cycle[0], cycle[-1])
                        self.assertEqual(report["peak"] % 2, 1 - report["player"])
                        self.assertEqual(report["peak"], max(graph[v].priority for v in cycle))
                        for v, w in zip(cycle, cycle[1:]):
                            self.assertIn(w, graph[v].edges)
                            if v in cert["move"]:
                                self.assertEqual(cert["move"][v], w)
                    candidates += 1
        print(f"2-vertex exhaustive: {games} games; {candidates} legal-shaped candidate certificates")

    def test_seeded(self):
        rng = random.Random(15015)
        for i in range(400):
            ids = [str(j) for j in range(3 + i % 4)]
            graph = {v: Vertex(rng.randrange(2), rng.randrange(9),
                               tuple(rng.sample(ids, rng.randint(1, min(3, len(ids)))))) for v in ids}
            self.check_solution(graph)
        print("seed=15015: 400 arenas, 3–6 vertices, outdegree 1–3")

    def test_multicolour_forged_certificates(self):
        rng = random.Random(31515)
        total = 0
        for i in range(250):
            ids = [str(j) for j in range(3 + i % 3)]
            graph = {v: Vertex(rng.randrange(2), rng.randrange(8),
                               tuple(rng.sample(ids, rng.randint(1, len(ids))))) for v in ids}
            for policy in range(6):
                winners = {v: policy if policy < 2 else rng.randrange(2) for v in ids}
                moves = {v:rng.choice(node.edges) for v, node in graph.items() if node.owner == winners[v]}
                cert = {"convention":"max-even", "winner":winners, "move":moves}
                result = verify(graph, cert)
                self.assertEqual(result["valid"], oracle_verify(graph, cert), (graph, cert))
                if result.get("reason") == "bad-cycle":
                    cycle = result["cycle"]
                    self.assertGreater(len(cycle), 1)
                    self.assertEqual(cycle[0], cycle[-1])
                    self.assertEqual(max(graph[v].priority for v in cycle), result["peak"])
                    self.assertEqual(result["peak"] % 2, 1 - result["player"])
                    for v, w in zip(cycle, cycle[1:]):
                        self.assertEqual(winners[v], result["player"])
                        self.assertIn(w, graph[v].edges if v not in moves else (moves[v],))
                total += 1
        print(f"seed=31515: {total} candidate certificates on 250 multicolour arenas")

    def test_even_subcycle_inside_odd_component(self):
        # At threshold 0, transient pre has no return. At 2, b and c close.
        # The maximal SCC in the full graph also contains the winning-colour outer.
        graph = {"pre":Vertex(1, 0, ("outer",)), "outer":Vertex(0, 7, ("b",)),
                 "b":Vertex(0, 2, ("c",)), "c":Vertex(0, 1, ("b","outer"))}
        cert = {"convention":"max-even", "winner":dict.fromkeys(graph, 1), "move":{"pre":"outer"}}
        self.assertEqual(verify(graph, cert),
                         {"valid":False, "reason":"bad-cycle", "player":1, "peak":2, "cycle":["b","c","b"]})

    def test_known_certificate(self):
        graph = parse_game(read_json(BASE / "examples/crossroads.json"))
        result = solve(graph)
        self.assertEqual(result, read_json(BASE / "examples/crossroads.cert.json"))
        self.assertEqual(result["move"]["relay"], "lamp")
        self.assertEqual(result["move"]["trap"], "trap")
        result["move"]["relay"] = "relay"
        self.assertEqual(verify(graph, result)["cycle"], ["relay", "relay"])
        result["move"]["relay"] = "gate"
        self.assertEqual(verify(graph, result)["reason"], "illegal-move")
        result["move"]["relay"] = "lamp"
        result["move"]["gate"] = "trap"
        self.assertEqual(verify(graph, result)["edge"], ["gate", "trap"])

    def test_nonbottom_odd_cycle_and_finite_high_color(self):
        # a-b is a nonbottom SCC, with an additional escape to the even sink.
        graph = {"a":Vertex(1, 1, ("b","sink")), "b":Vertex(0, 3, ("a",)),
                 "sink":Vertex(0, 4, ("sink",)), "high":Vertex(0, 99, ("sink",))}
        cert = {"convention":"max-even","winner":dict.fromkeys(graph, 0),
                "move":{"b":"a","sink":"sink","high":"sink"}}
        report = verify(graph, cert)
        self.assertEqual(report["cycle"], ["b","a","b"])
        self.assertEqual(solve(graph)["winner"], {"a":1,"b":1,"sink":0,"high":0})

    def test_bad_inputs(self):
        def row(**updates):
            return dict({"id":"x", "owner":0, "priority":2, "edges":["x"]}, **updates)
        for data in ([], {}, {"vertices":[]}, {"vertices":[row(),row()]},
                     *({"vertices":[x]} for x in [row(owner=True),row(priority=-1),row(priority=False),
                       row(edges=[]), row(edges=["y"]), row(edges=["x","x"]), row(id=[])])):
            with self.subTest(data=data), self.assertRaises(FormatError):
                parse_game(data)
        graph = {"x": Vertex(0, 2, ("x",))}
        for change in ({"winner":{}},{"winner":{"x":False}},{"move":{}},{"move":{"x":[]}},
                       {"move":{"extra":"x","x":"x"}},{"convention":"min-even"}):
            with self.subTest(change=change), self.assertRaises(FormatError):
                verify(graph, {**solve(graph), **change})

    def test_cli_exit_codes(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-B", "game.py", *args], cwd=BASE, capture_output=True)
        r = cli("check","examples/hidden-cycle.json","examples/false-cert.json")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["cycle"], ["inner","inner"])
        r = cli("solve","examples/broken.json")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown successor", json.loads(r.stderr)["error"])
        r = cli("solve","examples/duplicate-key.json")
        self.assertEqual(r.returncode, 2)
        self.assertIn("duplicate JSON key", json.loads(r.stderr)["error"])
        self.assertEqual(cli("check","examples/crossroads.json","examples/crossroads.cert.json").returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
