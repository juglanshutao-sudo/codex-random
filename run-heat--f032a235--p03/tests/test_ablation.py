import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Ablation(unittest.TestCase):
    def test_paired_negative_control_and_common_state_witness(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)
            proc = subprocess.run([sys.executable, "-B", "ablation.py", "results/grid.csv", str(dest)],
                                  cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with (dest / "ablation.csv").open() as f:
                records = list(csv.DictReader(f))
            drift = [r for r in records if r["family"] == "drift" and r["before"] == "cold"
                     and r["after"] == "heat" and r["metric"] == "miss_p95"]
            self.assertEqual(len(drift), 20)
            self.assertEqual(sum(float(r["delta"]) < 0 for r in drift), 1)
            self.assertEqual(sum(float(r["delta"]) > 0 for r in drift), 8)
            w = json.loads((dest / "decision.json").read_text())
            self.assertNotEqual(w["cold"]["id"], w["heat"]["id"])
            self.assertLessEqual(max(w[p]["input_bytes"] for p in ("cold", "heat")), w["credit"])
