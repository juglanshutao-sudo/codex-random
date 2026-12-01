import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReplayCLI(unittest.TestCase):
    def test_generate_replay_and_audit(self):
        with tempfile.TemporaryDirectory() as d:
            trace = Path(d) / "trace.csv"
            audit = Path(d) / "audit.jsonl"
            p = subprocess.run([sys.executable, "-B", "run_heat.py", "generate", "drift",
                                "--seed", "100", "--events", "3000", "--out", trace],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            import json
            p = subprocess.run([sys.executable, "-B", "run_heat.py", "replay", trace,
                                "--policy", "heat", "--audit", audit], cwd=ROOT,
                               check=True, capture_output=True, text=True)
            result = json.loads(p.stdout)
            self.assertEqual(result["events"], 3000)
            self.assertEqual(result["hits"] + result["misses"] + result["writes"], 3000)
            rows = [json.loads(line) for line in audit.read_text().splitlines()]
            self.assertTrue(any(r["kind"] == "merge" for r in rows))
            self.assertEqual(len([r for r in rows if r["kind"] == "get"]), result["hits"] + result["misses"])
            self.assertEqual(result["online_read"], sum(r["input_bytes"] for r in rows
                             if r["kind"] == "merge" and r["phase"] == "online"))

    def test_malformed_event_reports_position(self):
        with tempfile.TemporaryDirectory() as d:
            trace = Path(d) / "bad.csv"
            trace.write_text("op,key,value\nPUT,1,0\nDELETE,5,7\n")
            p = subprocess.run([sys.executable, "-B", "run_heat.py", "replay", trace], cwd=ROOT,
                               capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("line 3", p.stderr)

    def test_empty_file_and_zero_online_budget_have_defined_results(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "empty.csv"
            path.write_text("op,key,value\n")
            p = subprocess.run([sys.executable, "-B", "run_heat.py", "replay", path, "--grant", "0"],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            result = json.loads(p.stdout)
            for name in ("wa", "hit_p95", "miss_p95"):
                self.assertIsNone(result[name])
            self.assertEqual(result["events"], 0)
