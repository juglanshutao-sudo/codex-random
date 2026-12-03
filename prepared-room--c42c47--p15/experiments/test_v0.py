"""Regression oracle for the crash cut at the prepared record."""
from pathlib import Path
import subprocess
import sys
import unittest


class CoreCut(unittest.TestCase):
    def test_same_local_record_admits_both_global_outcomes(self):
        demo = Path(__file__).with_name("v0.py")
        self.assertTrue(demo.exists(), "V0 recovery cut experiment missing")
        import json
        proc = subprocess.run([sys.executable, str(demo)], check=True, capture_output=True)
        runs = json.loads(proc.stdout)
        self.assertEqual(["PREPARED"], runs[0]["a_at_cut"])
        self.assertEqual(runs[0]["a_at_cut"], runs[1]["a_at_cut"])
        self.assertEqual(["COMMIT", "ABORT"], [r["a_after_recovery"] for r in runs])


if __name__ == "__main__":
    unittest.main()
