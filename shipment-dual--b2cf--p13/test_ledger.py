import unittest
from test_ship import example
from model import Arc, Network
from ship import solve
from verify import verify


class DualLedger(unittest.TestCase):
    def test_harbor_and_rebate(self):
        cases = [
            ("harbor", {"Port": 40, "Hub": 0, "City": -5, "River": 0},
             {"city-contract": 8, "hub-trunk": 0, "city-feeder": 0,
              "river-feeder": 0, "return-credit": 4, "river-direct": 0}, 47),
            ("rebate", {"West": 2, "East": 0}, {"contract": 4, "overflow": 0, "return": -2}, 4),
        ]
        for name, nodes, arcs, objective in cases:
            with self.subTest(name=name):
                network = example(name)
                audit = verify(network, solve(network))
                self.assertEqual({r["node"]: r["dual_contribution"] for r in audit["node_ledger"]}, nodes)
                self.assertEqual({r["arc"]: r["dual_contribution"] for r in audit["ledger"]}, arcs)
                self.assertEqual((audit["node_subtotal"], audit["arc_subtotal"]),
                                 (sum(nodes.values()), sum(arcs.values())))
                self.assertEqual((audit["cost"], audit["dual_bound"], audit["gap"]),
                                 (objective, objective, 0))

    def test_bound_labels_and_gauge(self):
        net = example("rebate")
        certificate = solve(net)
        certificate["potential"] = {v: p + 17 for v, p in certificate["potential"].items()}
        audit = verify(net, certificate)
        self.assertEqual([r["bound_used"] for r in audit["ledger"]], ["lower", "either", "upper"])
        self.assertEqual(audit["node_subtotal"], 2)
        self.assertEqual(audit["arc_subtotal"], 2)
        fixed = Network({"N": 0}, (Arc("locked", "N", "N", 2, 2, -3),))
        row = verify(fixed, solve(fixed))["ledger"][0]
        self.assertEqual((row["bound_used"], row["reduced_cost"], row["dual_contribution"]),
                         ("fixed", -3, -6))
        self.assertEqual((row["forward_rc"], row["reverse_rc"]), (None, None))
