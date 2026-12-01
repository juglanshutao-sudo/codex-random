import copy
import json
import subprocess
import sys
import unittest
from itertools import combinations_with_replacement

import atlas


class MergeTests(unittest.TestCase):
    def test_boundary(self):
        for values, fanin in [([], 2), ([-1], 2), ([True], 2), ([1.0], 2), ([1, 2], 1)]:
            with self.assertRaises(ValueError):
                atlas.analyze(values, fanin)
        for sizes in [[123], [0], [0, 0, 0]]:
            result = atlas.analyze(sizes, 3)
            self.assertTrue(atlas.verify(result))
            self.assertEqual(result["shortest"]["written"], 0)

    def test_counterexamples(self):
        result = atlas.analyze([1, 1, 2, 5], 2)
        self.assertEqual((result["sequential"]["written"], result["sequential"]["depth"]), (18, 2))
        self.assertEqual((result["shortest"]["written"], result["shortest"]["depth"]), (15, 3))
        self.assertEqual(result["shortest"]["write_amplification"], 15/9)
        self.assertEqual(result["pareto"], [[2,18],[3,15]])
        self.assertIsNone(atlas.analyze([0], 2)["shortest"]["write_amplification"])
        self.assertEqual([r["minimum_written"] for r in result["frontier"]], [None, None, 18, 15])
        equal = atlas.analyze([1, 1, 1, 1], 3)
        self.assertEqual(equal["shortest"]["written"], 6)
        self.assertEqual(equal["sequential"]["written"], 7)

    def test_unrestricted_matches_exact(self):
        for values in combinations_with_replacement([0, 1, 6], 5):
            for fanin in [2, 3, 4, 8]:
                result = atlas.analyze(list(values), fanin)
                self.assertTrue(atlas.verify(result))
                self.assertEqual(result["shortest"]["written"], result["frontier"][-1]["minimum_written"])

    def test_certificate_tampering(self):
        result = atlas.analyze([1, 1, 2, 5], 2)
        for path in ["cost", "tree", "infeasible", "missing"]:
            bad = copy.deepcopy(result)
            if path == "cost":
                bad["frontier"][2]["minimum_written"] -= 1
            elif path == "tree":
                bad["frontier"][3]["steps"][0][0] = 999
            elif path == "infeasible":
                bad["frontier"][0]["minimum_written"] = 0
            else:
                bad["frontier"].pop()
            with self.assertRaises(ValueError):
                atlas.verify(bad)

    def test_disk(self):
        sizes = [0, 1, 513, 17, 2049, 263]
        plans = atlas.analyze(sizes, 3)
        receipts = atlas.disk_verify(plans)
        for policy in ["sequential", "shortest"]:
            self.assertEqual(receipts[policy]["written"], plans[policy]["written"])
            self.assertEqual(receipts[policy]["final_bytes"], sum(sizes))
            self.assertEqual(receipts[policy]["sha256"], receipts["expected_sha256"])
        self.assertEqual(atlas.disk_verify(atlas.analyze([0], 2))["shortest"]["written"], 0)

    def test_cli(self):
        proc = subprocess.run([sys.executable, "-B", "atlas.py", "plan", "--fanin", "3", "1", "1", "1", "1"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["shortest"]["written"], 6)
        proc = subprocess.run([sys.executable, "-B", "atlas.py", "plan", "--fanin", "1", "1"], capture_output=True)
        self.assertEqual(proc.returncode, 2)
