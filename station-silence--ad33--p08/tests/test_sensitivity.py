import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.leaveout_holdout import run_experiment
from tools.verify_sensitivity import compare_ledgers


class ExtensionTest(unittest.TestCase):
    def test_selection_scope_and_recovery(self):
        run = subprocess.run([sys.executable,"-B",str(ROOT/"tools/verify_scope.py")],
                             capture_output=True, text=True, check=True)
        results = json.loads(run.stdout)
        self.assertEqual(sum(row["exit"] == 2 for row in results), 3)
        self.assertEqual(len(results), 7)
        self.assertTrue(all(row.get("same_destination_retry_exit", 0) == 0 for row in results))

    def test_daily_full_roster_removals(self):
        counts = compare_ledgers()
        self.assertEqual(counts["ledgers"], 640)
        self.assertEqual(set(counts["outcomes"]), {"unchanged","shortened","split","disappeared"})
        self.assertEqual(set(counts["fragment_boundaries"]), {"window_edge","unknown_coverage","observed_break"})

    def test_real_masked_copies_and_ordinary_station_filter(self):
        result = run_experiment()
        self.assertEqual(result["original_event_count"], 0)
        self.assertEqual(result["independent_full_cli_removals"], 9)


if __name__ == "__main__":
    unittest.main()
