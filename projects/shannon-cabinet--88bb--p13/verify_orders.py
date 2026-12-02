"""Check exact search, bounded search and independently count reachable subfunctions."""
from itertools import permutations
import unittest

from verify_cli import cli
import json


def table_size(order):
    # Reduce a full two-pair equality decision tree by structural equality.
    unique = set()

    def branch(values):
        if len(values) == len(order):
            return int(values["a"] == values["x"] and values["b"] == values["y"])
        variable = order[len(values)]
        low, high = (branch({**values, variable: bit}) for bit in (0, 1))
        if low == high:
            return low
        node = (variable, low, high)
        unique.add(node)
        return node

    branch({})
    return len(unique)


class OrderTests(unittest.TestCase):
    def report(self, *args):
        process = cli(*args, "--json")
        self.assertEqual(process.returncode, 0, process.stderr)
        return json.loads(process.stdout)["order_search"]

    def test_exact(self):
        sizes = {order: table_size(order) for order in permutations("abxy")}
        r = self.report("(a <-> x) & (b <-> y)", "0", "--order", "a,b,x,y", "--search", "24")
        self.assertEqual(r["attempted"], len(sizes))
        self.assertTrue(r["global_minimum_proven"])
        self.assertEqual(sizes[tuple(r["best_order"])], min(sizes.values()))
        self.assertEqual((r["initial_shared_nodes"], r["best_shared_nodes"]), (9, 6))

    def test_budget_and_limited_candidates(self):
        args = ("(a <-> x) & (b <-> y)", "0", "--order", "a,x,b,y")
        exact = self.report(*args, "--search", "24", "--node-limit", "11")
        self.assertEqual((exact["attempted"], exact["limited"]), (24, 16))
        self.assertFalse(exact["global_minimum_proven"])
        small = self.report(*args, "--search", "1")
        self.assertEqual((small["attempted"], small["stop"]), (1, "trial budget"))
        self.assertFalse(small["global_minimum_proven"])

    def test_insertion(self):
        r = self.report("--case", "examples/word-equality.json", "--search", "256")
        self.assertEqual((r["initial_shared_nodes"], r["best_shared_nodes"]), (45, 12))
        self.assertFalse(r["global_minimum_proven"])
        fresh = cli("--case", "examples/word-equality.json", "--order", ",".join(r["best_order"]), "--json")
        replay = json.loads(fresh.stdout)["reports"][0]
        self.assertTrue(replay["equivalent"])
        self.assertEqual(replay["satisfying"]["left"], 16)
        self.assertEqual(replay["shared_decision_nodes"], r["best_shared_nodes"])

    def test_empty(self):
        r = self.report("1", "0", "--search", "1")
        self.assertEqual((r["attempted"], r["limited"], r["best_shared_nodes"]), (1, 0, 0))
        self.assertTrue(r["global_minimum_proven"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
