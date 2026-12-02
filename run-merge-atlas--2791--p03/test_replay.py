import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import atlas
from test_receipts import verify_cli


class PhysicalReplay(unittest.TestCase):
    def test_forged_consistent_hash(self):
        doc = atlas.analyze([1, 1, 2, 5], 2)
        doc["disk"] = atlas.disk_verify(doc)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "receipt.json"
            path.write_text(json.dumps(doc))
            good = verify_cli(path, "--replay-disk")
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertIs(json.loads(good.stdout)["physical_replay"], True)
            forged = copy.deepcopy(doc)
            for key in ("sequential", "shortest"):
                forged["disk"][key]["sha256"] = "0"*64
            forged["disk"]["expected_sha256"] = "0"*64
            path.write_text(json.dumps(forged))
            self.assertEqual(verify_cli(path).returncode, 0)
            self.assertEqual(verify_cli(path, "--replay-disk").returncode, 2)

    def test_write_budget_and_run_count(self):
        doc = atlas.analyze([1, 1, 2, 5], 2)  # 9 initial + 18 batch + 15 shortest
        self.assertEqual(atlas.disk_verify(doc, max_bytes=42)["shortest"]["written"], 15)
        with self.assertRaisesRegex(ValueError, "42"):
            atlas.disk_verify(doc, max_bytes=41)
        empty = atlas.analyze([0]*9, 2)
        with self.assertRaisesRegex(ValueError, "9"):
            atlas.disk_verify(empty, max_runs=8)
        self.assertEqual(atlas.disk_verify(empty, max_runs=9, max_bytes=0)["shortest"]["written"], 0)

    def test_witness_replay(self):
        for budget, cost in [(2, 18), (3, 15)]:
            command = [sys.executable, "-B", "atlas.py", "replay-witness",
                       "evidence/counterexample-certificate.json", "--budget", str(budget)]
            proc = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            result = json.loads(proc.stdout)
            self.assertEqual(result["witness"]["written"], cost)
            self.assertEqual(sum(result["witness"]["step_bytes"]), cost)
            self.assertEqual(result["witness"]["sha256"], result["expected_sha256"])

    def test_unavailable_budgets(self):
        for values, budget in [([1,1,2,5], 1), ([1], 1), ([1]*9, 2), ([1], -1)]:
            with self.subTest(values=values, budget=budget):
                with self.assertRaises(ValueError):
                    atlas.replay_witness(atlas.analyze(values, 2), budget)

    def test_replay_requires_attached_receipt(self):
        proc = verify_cli(Path("evidence/counterexample-certificate.json"), "--replay-disk")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("receipt", proc.stderr)
