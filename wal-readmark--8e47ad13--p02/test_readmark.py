import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path

import wal_readmark as lab

ROOT = Path(__file__).resolve().parent


class ReadMarkTests(unittest.TestCase):
    def check_record(self, data):
        n = data["requested"]["spacing"]
        repeats = data["requested"]["repeats"]
        self.assertEqual(len(data["trials"]), 3 * repeats)
        self.assertEqual({(t["repeat"], t["branch"]) for t in data["trials"]},
                         {(i, b) for i in range(1, repeats + 1) for b in lab.ORDERS})
        for t in data["trials"]:
            with self.subTest(branch=t["branch"], repeat=t["repeat"]):
                self.assertEqual(t["settings"], dict(page_size=4096, synchronous=2,
                                 wal_autocheckpoint=0, journal_mode="wal"))
                self.assertEqual(t["marks"], {"A": 1, "B": n + 1})
                self.assertEqual(len(t["commit_ns"]), 2 * n + 1)
                self.assertTrue(all(duration >= 0 for duration in t["commit_ns"]))
                a, b, c, d = t["stages"]
                self.assertEqual([s["stage"] for s in t["stages"]],
                                 ["both", "first_out", "all_out", "truncated"])
                for s in t["stages"]:
                    self.assertEqual(s["busy"], 0)
                    self.assertGreaterEqual(s["log"], s["backfilled"])
                    self.assertGreaterEqual(s["backfilled"], 0)
                    self.assertEqual(s["latest"], 2 * n + 1)
                self.assertEqual([s["mode"] for s in t["stages"]],
                                 ["PASSIVE", "PASSIVE", "PASSIVE", "TRUNCATE"])
                expected_marks = {} if t["branch"] == "no-reader" else t["marks"]
                self.assertEqual(a["readers"], expected_marks)
                remaining = {"older-first": {"B": n + 1}, "newer-first": {"A": 1},
                             "no-reader": {}}[t["branch"]]
                self.assertEqual(b["readers"], remaining)
                self.assertEqual(c["readers"], {})
                self.assertEqual(d["readers"], {})
                self.assertEqual(a["log"], b["log"])
                self.assertEqual(a["log"], c["log"])
                if t["branch"] == "older-first":
                    self.assertLess(a["backfilled"], b["backfilled"])
                    self.assertLess(b["backfilled"], c["backfilled"])
                elif t["branch"] == "newer-first":
                    self.assertEqual(a["backfilled"], b["backfilled"])
                    self.assertLess(b["backfilled"], c["backfilled"])
                else:
                    self.assertEqual(a["backfilled"], a["log"])
                    self.assertEqual(b["backfilled"], b["log"])
                self.assertEqual(c["backfilled"], c["log"])
                self.assertGreater(c["wal_bytes"], 0)
                self.assertEqual([d[k] for k in ("log", "backfilled", "wal_bytes")], [0, 0, 0])

    def test_recorded_default(self):
        self.check_record(json.loads((ROOT / "evidence/default.json").read_text()))

    def test_cli_smallest_and_report(self):
        with tempfile.TemporaryDirectory() as td:
            data = subprocess.check_output([sys.executable, str(ROOT / "wal_readmark.py"),
                                           "run", "--spacing", "1", "--repeats", "1",
                                           "--temp-parent", td], cwd=td, text=True)
            self.assertEqual(list(Path(td).iterdir()), [])
            self.check_record(json.loads(data))
            sample = Path(td) / "sample.json"
            sample.write_text(data)
            report = subprocess.check_output([sys.executable, str(ROOT / "wal_readmark.py"),
                                              "report", str(sample)], cwd=td, text=True)
            self.assertIn("H1 newer-first: 1/1", report)
            self.assertIn("H2: 3/3", report)

    def test_deferred_begin_without_select(self):
        with tempfile.TemporaryDirectory() as td, ExitStack() as st:
            path = Path(td) / "test.db"
            writer, reader = (lab.connect(st, path) for _ in range(2))
            writer.executescript("PRAGMA journal_mode=WAL; PRAGMA wal_autocheckpoint=0;"
                                 "CREATE TABLE example(n); INSERT INTO example VALUES(0);")
            reader.execute("BEGIN")
            writer.execute("UPDATE example SET n=1")
            busy, log, filled = writer.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()
            self.assertEqual(busy, 0)
            self.assertEqual(filled, log)
            self.assertEqual(reader.execute("SELECT n FROM example").fetchone(), (1,))

    def test_invalid_spacing(self):
        result = subprocess.run([sys.executable, str(ROOT / "wal_readmark.py"),
                                 "run", "--spacing", "0"], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"positive", result.stderr)

    def test_invalid_checkpoint_cannot_support_prediction(self):
        saved = json.loads((ROOT / "evidence/default.json").read_text())
        trial = next(t for t in saved["trials"] if t["branch"] == "no-reader")
        trial["stages"][0].update(log=-1, backfilled=-1)
        with self.assertRaisesRegex(ValueError, "invalid checkpoint"):
            lab.report(saved)
        trial["stages"].pop(0)
        with self.assertRaisesRegex(ValueError, "checkpoint evidence"):
            lab.report(saved)

    def test_nearest_rank(self):
        self.assertEqual(lab.nearest([90, 20, 40, 10], .5), 20)
        self.assertEqual(lab.nearest([90, 20, 40, 10], .99), 90)


if __name__ == "__main__":
    unittest.main()
