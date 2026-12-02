import csv
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import cancel, seconds
from feed import Feed
from service_delta import compare

D = date.fromisoformat


class Kernel(unittest.TestCase):
    def test_multiset_oracle_with_renumbering(self):
        rng = random.Random(20261202)
        for trial in range(150):
            a = [(rng.choice([0, 30, 86399, 90000]), f"a{i}") for i in range(rng.randrange(15))]
            b = [(rng.choice([0, 30, 86399, 90000]), f"b{i}") for i in range(rng.randrange(15))]
            left, right = Counter(t for t, i in a), Counter(t for t, i in b)
            matched, removed, added = cancel(a, b)
            self.assertEqual(matched, sum((left & right).values()), trial)
            self.assertEqual(Counter(t for t, i in removed), left - right)
            self.assertEqual(Counter(t for t, i in added), right - left)

    def test_gtfs_clock(self):
        self.assertEqual(seconds("1:05:00"), 3900)
        self.assertEqual(seconds("25:05:00"), 90300)
        for bad in ["1:60:00", "25:05", "-1:00:00"]:
            with self.assertRaises(ValueError):
                seconds(bad)


class Workflow(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.tmp = Path(self.workspace.name)
        self.old, self.new = self.tmp/"old", self.tmp/"new"
        shutil.copytree(ROOT/"examples/before", self.old)
        shutil.copytree(ROOT/"examples/after", self.new)

    def report(self, day="2026-12-25", end=None):
        return compare(Feed(self.old), Feed(self.new), D(day), D(end or day))

    def run_cli(self, *extra):
        return subprocess.run([sys.executable, str(ROOT/"service_delta.py"), str(self.old),
                               str(ROOT/"examples/after.zip"), "--start", "2026-12-24", "--end",
                               "2026-12-27", "--out", str(self.tmp/"result"), *extra],
                              text=True, capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

    def test_clock_collision_and_source_lines(self):
        report = self.report()
        added = [r for r in report["changes"] if r["action"] == "added" and r["direction"] == "0"]
        self.assertEqual(len(added), 1)
        r = added[0]
        self.assertEqual((r["date"], r["departure"], r["trip_id"], r["stop_sequence"]),
                         ("2026-12-25", "25:05:00", "night_extra", 2))
        lost = next(r for r in report["changes"] if r["trip_id"] == "early_old")
        self.assertEqual(lost["same_service_other_feed"]["source"], {"file": "calendar_dates.txt", "line": 4, "exception_type": "2"})
        self.assertEqual(lost["calendar"]["file"], "calendar.txt")
        self.assertEqual([r["net"] for r in report["summary"]], [0, 0])
        self.assertEqual(len(report["changes"]), 4)

    def test_id_roll_and_unordered_stops(self):
        self.assertEqual(self.report("2026-12-24")["changes"], [])

    def test_exception_only_calendar(self):
        for p in (self.old, self.new):
            (p/"calendar.txt").unlink()
            with (p/"calendar_dates.txt").open("a") as f:
                f.write("DAILY,20261224,1\n")
        self.assertEqual(len(self.report()["changes"]), 3)
        self.assertEqual(self.report("2026-12-24")["summary"][0]["matched"], 1)

    def test_missing_clock_is_local_and_no_later_substitution(self):
        path = self.new/"stop_times.txt"
        path.write_text(path.read_text().replace("night,25:05:00,25:05:00,Q,2", "night,25:05:00,,Q,2"))
        report = self.report()
        self.assertFalse(report["fully_comparable"])
        self.assertEqual(report["summary"][0]["status"], "unsupported")
        self.assertIsNone(report["summary"][0]["before"])
        self.assertEqual(report["issues"][0]["reason"], "missing first departure (stop_times.txt)")
        self.assertEqual({r["direction"] for r in report["changes"]}, {"1"})

    def test_missing_all_stops_for_one_trip(self):
        p = self.new/"stop_times.txt"
        p.write_text("".join(l for l in p.read_text().splitlines(True) if not l.startswith("night,")))
        self.assertEqual(self.report()["issues"][0]["reason"], "missing stop_times")

    def test_frequency_and_one_sided_coverage(self):
        report = self.report("2026-12-26", "2026-12-28")
        self.assertEqual([r["status"] for r in report["coverage"]], ["overlap", "after_only", "outside_both"])
        self.assertEqual(len(report["issues"]), 2)
        self.assertTrue(all(r["date"] == "2026-12-26" for r in report["summary"]))
        self.assertEqual(report["changes"], [])

    def test_bookable_stop(self):
        p = self.new/"stop_times.txt"
        with p.open() as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            r["start_pickup_drop_off_window"] = "10:00:00" if r["trip_id"] == "night" and r["stop_id"] == "W" else ""
        with p.open("w", newline="") as f:
            writer = csv.DictWriter(f, rows[0])
            writer.writeheader()
            writer.writerows(rows)
        self.assertIn("booking_window", self.report()["issues"][0]["reason"])

    def test_timezone_mismatch(self):
        p = self.new/"agency.txt"
        p.write_text(p.read_text().replace("Europe/London", "Europe/Paris"))
        with self.assertRaisesRegex(ValueError, "timezones"):
            self.report()

    def test_invalid_feed_fails_without_writing(self):
        with (self.old/"calendar_dates.txt").open("a") as f:
            f.write("XMAS,20261225,2\n")
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("calendar_dates.txt:4", result.stderr)
        self.assertFalse((self.tmp/"result").exists())

    def test_directory_and_zip_entrypoint_strict_mode(self):
        result = self.run_cli("--require-complete")
        self.assertEqual(result.returncode, 3)
        folder = self.tmp/"result"
        report = json.loads((folder/"report.json").read_text())
        self.assertEqual(len(report["changes"]), 4)
        self.assertEqual(len(report["inputs"]["after"]["zip_sha256"]), 64)
        with (folder/"changes.csv").open() as f:
            self.assertEqual(len(list(csv.DictReader(f))), 4)
        self.assertEqual(self.run_cli().returncode, 2)

    def test_corrupt_archive_and_missing_timetable(self):
        (self.old/"stop_times.txt").unlink()
        self.assertEqual(self.run_cli().returncode, 2)
        invalid = self.tmp/"broken.zip"
        invalid.write_bytes(b"bad archive")
        result = subprocess.run([sys.executable, str(ROOT/"service_delta.py"), str(invalid), str(self.new),
                                 "--start", "2026-12-24", "--end", "2026-12-24", "--out", str(self.tmp/"out")],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
