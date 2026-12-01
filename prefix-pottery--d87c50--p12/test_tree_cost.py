from itertools import combinations_with_replacement
import json
from pathlib import Path
import subprocess
import sys
import unittest

from oracle import minimum
from tree_cost import tree_minimum


class FrontierTests(unittest.TestCase):
    def test_frontier_against_cartesian(self):
        for n in range(1, 7):
            for cap in range(1, 5):
                if n > 2**cap:
                    continue
                for weights in combinations_with_replacement((1, 2, 5), n):
                    self.assertEqual(tree_minimum(weights, cap)[0], minimum(weights, cap))

    def test_boundaries(self):
        for n, cap, cost in [(0, 1, 0), (1, 1, 5), (256, 8, 5*256*8)]:
            self.assertEqual(tree_minimum([5]*n, cap)[0], cost)
        for weights, cap in [([1]*9, 3), ([1,2], 17)]:
            with self.assertRaises(ValueError):
                tree_minimum(weights, cap)

    def test_cli(self):
        root = Path(__file__).resolve().parent
        cmd = [sys.executable, "-B", root / "prefix.py", "audit", root / "examples/counts.json"]
        proc = subprocess.run(cmd+["--max-bits","4"], capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        obj = json.loads(proc.stdout)
        self.assertEqual(obj["payload_bits"], 4508)
        self.assertEqual(obj["optimality"]["minimum_bits"], 4508)
        self.assertEqual(obj["optimality"]["excess_bits"], 0)
        self.assertGreater(obj["optimality"]["frontier_states"], 0)
        proc = subprocess.run(cmd+["--max-bits","17"], capture_output=True)
        self.assertEqual((proc.returncode, proc.stdout), (2, b""))
