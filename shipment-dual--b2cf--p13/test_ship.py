"""Reproducible oracle and tamper checks. Run python3 -B -m unittest -v."""
import copy
import csv
import itertools
import random
import subprocess
import sys
import unittest
from pathlib import Path

from model import Arc, Network, parse_network, read_json
from ship import solve
from verify import verify

BASE = Path(__file__).resolve().parent


def example(name):
    return parse_network(read_json(BASE / "examples" / (name + ".json")))


def oracle(net):
    best = None
    assignments = 0
    for flow in itertools.product(*(range(a.lower, a.upper + 1) for a in net.arcs)):
        assignments += 1
        balance = dict.fromkeys(net.supplies, 0)
        cost = 0
        for arc, x in zip(net.arcs, flow):
            balance[arc.tail] += x
            balance[arc.head] -= x
            cost += arc.cost * x
        if balance == net.supplies and (best is None or cost < best):
            best = cost
    return best, assignments


def generated(seed):
    rng = random.Random(7013 + seed)
    nodes = [f"N{i}" for i in range(rng.randint(1, 4))]
    arcs = []
    supplies = dict.fromkeys(nodes, 0)
    for j in range(rng.randint(0, 6)):
        lo = rng.randint(0, 2)
        edge = Arc(f"L{j}", rng.choice(nodes), rng.choice(nodes), lo,
                   lo + rng.randint(0, 2), rng.randint(-5, 5))
        arcs.append(edge)
        x = rng.randint(edge.lower, edge.upper)
        supplies[edge.tail] += x
        supplies[edge.head] -= x
    if seed % 3 == 1:
        supplies[nodes[0]] += 1
        supplies[nodes[-1]] -= 1
    elif seed % 3 == 2:
        supplies[nodes[0]] -= 1
    return Network(supplies, tuple(arcs))


def corpus():
    for seed in range(600):
        net = generated(seed)
        expected, assignments = oracle(net)
        cert = solve(net)
        audit = verify(net, cert)
        status = audit.get("reason", "optimal")
        if (status == "optimal") != (expected is not None) or audit.get("cost") != expected:
            raise AssertionError((seed, net, cert, audit, expected))
        yield seed, len(net.supplies), len(net.arcs), assignments, expected, status, audit.get("cost")


class ShipmentTests(unittest.TestCase):
    def test_differential(self):
        self.assertEqual(sum(1 for _ in corpus()), 600)

    def test_fixtures(self):
        for name, cost in [("harbor", 47), ("rebate", 4)]:
            net = example(name)
            cert = solve(net)
            self.assertEqual(verify(net, cert)["dual_bound"], cost)
            self.assertEqual(oracle(net)[0], cost)
        result = verify(example("blocked"), solve(example("blocked")))
        self.assertEqual(result["incoming_lower"], {"return": 1})
        self.assertEqual(result["deficit"], 2)

    def test_gauge_and_tampered_claims(self):
        net = example("rebate")
        good = solve(net)
        shifted = copy.deepcopy(good)
        for node in shifted["potential"]:
            shifted["potential"][node] += 113
        self.assertEqual(verify(net, shifted)["gap"], 0)
        for field, key, value in [("flow", "contract", False), ("flow", "overflow", 0),
                                  ("flow", "return", 3), ("potential", "East", 200)]:
            bad = copy.deepcopy(good)
            bad[field][key] = value
            with self.assertRaises(ValueError):
                verify(net, bad)
        with self.assertRaises(ValueError):
            verify(net, dict(good, cost=good["cost"] + 1))
        # At cost 10 this feasible all-contract plan leaves a reverse residual
        # edge on an expensive contract; the verifier must reject it.
        bad = dict(good, flow={"contract": 2, "overflow": 0, "return": 0}, cost=10)
        with self.assertRaisesRegex(ValueError, "reverse residual"):
            verify(net, bad)

    def test_disconnected_negative_cycle(self):
        cap = 10**35
        net = Network({"A": 1, "B": -1, "X": 0, "Y": 0},
                      (Arc("direct", "A", "B", 0, 1, 10), Arc("rebate", "X", "Y", 0, cap, -7),
                       Arc("back", "Y", "X", 0, cap, 2), Arc("self", "B", "B", 0, 2, -1)))
        self.assertEqual(verify(net, solve(net))["cost"], 8 - 5 * cap)

    def test_bad_cut_and_imbalance(self):
        net = example("blocked")
        for inside in [["East"], [], ["NO"], ["West", "West"]]:
            with self.assertRaises(ValueError):
                verify(net, {"status": "infeasible", "reason": "cut", "inside": inside})
        wrong = {"status": "infeasible", "reason": "imbalance", "sum_supply": 0}
        with self.assertRaises(ValueError):
            verify(net, wrong)

    def test_bad_network(self):
        for val in [True, 2.5, "1"]:
            with self.assertRaises(ValueError):
                parse_network({"supplies": {"p": val}, "arcs": []})
        inp = read_json(BASE / "examples" / "harbor.json")
        for patch in [{"id": "hub-trunk"}, {"from": "absent"}, {"upper": -1}]:
            broken = copy.deepcopy(inp)
            broken["arcs"][0].update(patch)
            with self.assertRaises(ValueError):
                parse_network(broken)

    def test_cli_pipeline(self):
        for name in ["harbor", "blocked", "rebate"]:
            path = str(BASE / "examples" / (name + ".json"))
            proof = subprocess.check_output([sys.executable, "-B", BASE / "ship.py", path])
            receipt = subprocess.run([sys.executable, "-B", BASE / "verify.py", path, "-"],
                                     input=proof, capture_output=True, check=True)
            self.assertIn(b"verified", receipt.stdout)
        invalid = subprocess.run([sys.executable, "-B", BASE / "verify.py", path, "-"],
                                 input=b'{"status":"optimal","status":"infeasible"}',
                                 capture_output=True)
        self.assertEqual(invalid.returncode, 1)
        self.assertIn(b"duplicate JSON key", invalid.stderr)


if __name__ == "__main__":
    if sys.argv[1:] == ["--corpus"]:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("case", "nodes", "arcs", "exhaustive_assignments",
                         "oracle_cost", "verified", "certified_cost"))
        writer.writerows(corpus())
    else:
        unittest.main()
