import copy
import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path

from experiment import SEEDS, instance
from tandem import Shop, compare, exact, improve, move_stream, starts


EXAMPLE = Path(__file__).parent / "examples" / "print-shop.json"


class ShopTests(unittest.TestCase):
    def test_nonanticipatory_hand_timeline(self):
        spec = {"jobs": [{"id": "A", "family": "x", "m1": 2, "m2": 3},
                         {"id": "B", "family": "y", "m1": 9, "m2": 4}],
                "setup": {"m1": {"x": {"x": 0, "y": 1}, "y": {"x": 2, "y": 0}},
                          "m2": {"x": {"x": 0, "y": 5}, "y": {"x": 3, "y": 0}}}}
        shop = Shop(spec)
        t = shop.evaluate("AB", trace=True)
        self.assertEqual(t["operations"][1]["m2"],
                         {"setup_start": 12, "start": 17, "end": 21, "setup": 5, "idle_before": 7})
        self.assertEqual(t["makespan"], 21)
        self.assertEqual(shop.evaluate("BA"), 19)
        for account in t["machine_totals"].values():
            self.assertEqual(sum(account.values()), 21)

    def test_johnson_zero_setup_against_all_permutations(self):
        for seed in SEEDS:
            shop = Shop(instance(seed), 0)
            self.assertEqual(shop.evaluate(starts(shop)["johnson"]), exact(shop)["makespan"])

    def test_exact_certificate_count_and_trace(self):
        spec = json.loads(EXAMPLE.read_text(encoding="utf8"))
        shop = Shop(spec)
        result = compare(spec, 1, 24, 47)
        self.assertEqual(result["exact"]["makespan"], 44)
        self.assertEqual(result["exact"]["ties"], 2)
        self.assertEqual(result["exact"]["calls"], 720)
        self.assertEqual(shop.evaluate(result["exact"]["witness"]), 44)
        for run in result["runs"].values():
            self.assertEqual(run["calls"], 24)
            self.assertEqual(run["schedule"]["makespan"], run["end_makespan"])
            self.assertEqual(sorted(run["end"]), sorted(shop.jobs))

    def test_moves_and_budget(self):
        shop = Shop(instance(3100))
        order = tuple(shop.jobs)
        seen = set()
        for i, j in itertools.islice(move_stream(6, 47), 25):
            copy_order = list(order)
            copy_order.insert(j, copy_order.pop(i))
            seen.add(tuple(copy_order))
        self.assertEqual(len(seen), 25)
        self.assertEqual(improve(shop, order, 1, 47)["end"], list(order))
        self.assertEqual(improve(shop, order, 24, 47), improve(shop, order, 24, 47))

    def test_invalid_inputs(self):
        sample = instance(3102)
        cases = []
        for field, bad in [("family", ""), ("m1", False), ("m2", -4)]:
            item = copy.deepcopy(sample)
            item["jobs"][0][field] = bad
            cases.append(item)
        duplicate = copy.deepcopy(sample)
        duplicate["jobs"][1]["id"] = duplicate["jobs"][0]["id"]
        cases.append(duplicate)
        sample["setup"]["m2"]["A"].pop("C")
        cases.append(sample)
        for item in cases:
            with self.assertRaises(ValueError):
                Shop(item)
        proc = subprocess.run([sys.executable, str(EXAMPLE.parents[1] / "tandem.py"),
                               str(EXAMPLE), "--budget", "0"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("budget", proc.stderr)

    def test_limits(self):
        spec = {"jobs": [{"id": "a", "family": "A", "m1": 2, "m2": 4}],
                "setup": {m: {"A": {"A": 0}} for m in ["m1", "m2"]}}
        self.assertEqual(compare(spec, 0, 24, 47)["runs"]["family"]["calls"], 1)
        spec["jobs"] = [dict(spec["jobs"][0], id=str(i)) for i in range(9)]
        self.assertIsNone(compare(spec, 2, 17, 13)["exact"])


if __name__ == "__main__":
    unittest.main()
