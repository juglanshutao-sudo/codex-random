import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from journal import Geometry, Nor, recover
from ledger import cuts
from doublecuts import second_history, second_rows

ROOT = Path(__file__).resolve().parent
TRACE = ROOT / "examples/oven.json"
EVENTS = json.loads(TRACE.read_text())["events"]


class DoubleCutTests(unittest.TestCase):
    def test_first_reconciliation_depends_on_whole_window(self):
        g = Geometry(2, 2, 1, 2)
        media = Nor(g)
        firsts = list(cuts(media, ["old"], 1, "commit-last"))
        for first, expected in ((firsts[0], [(1, "fresh")]),
                                (firsts[-2], [(2, "fresh")]), (firsts[-1], [(2, "fresh")])):
            observations = list(second_rows(g, ["old"], first, "fresh", "commit-last", 1))
            self.assertTrue(all(row["ok"] for row, _ in observations))
            last, image = observations[-1]
            self.assertEqual(last["operation"], "ack")
            self.assertEqual(recover(Nor(g, image)), expected)

    def test_first_violation_has_no_valid_history(self):
        g = Geometry(2, 1, 1, 4)
        media = Nor(g)
        list(cuts(media, ["one"], 1, "publish-first"))
        bad = next(c for c in cuts(media, ["one", "two"], 2, "publish-first") if not c.row["ok"])
        with self.assertRaisesRegex(ValueError, "first cut already violates"):
            second_history(["one", "two"], bad, "fresh")

    def test_early_double_failure_replays_from_raw_matrix(self):
        def run(*args):
            return subprocess.run([sys.executable, ROOT / "doublecuts.py", *args],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "double.csv.gz"
            image = Path(directory) / "double.bin"
            policy = ["--append", "2", "--next", "after reboot", "--adapter", "publish-first"]
            result = run("sweep", TRACE, *policy, "--output", output)
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            with gzip.open(output, "rt") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), report["second_cuts"])
            self.assertEqual(sum(r["ok"] == "False" for r in rows), report["invalid_second_cuts"])
            first = next(r for r in rows if r["ok"] == "False")
            self.assertEqual((first["first_cut"], first["second_cut"]), ("1", "20"))
            replay = run("replay", TRACE, *policy, "--first-cut", "1", "--second-cut", "20",
                         "--image", image)
            self.assertEqual(replay.returncode, 1)
            self.assertEqual(json.loads(replay.stdout)["observed"], [])
            self.assertEqual(recover(Nor(Geometry(2, 3, 2, 4), image.read_bytes())), [])
            self.assertEqual(json.loads(first["before"]), [[1, EVENTS[0]]])
            self.assertEqual(json.loads(first["after"]), [[1, EVENTS[0]], [2, "after reboot"]])


if __name__ == "__main__":
    unittest.main()
