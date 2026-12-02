import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

PROJECT = Path(__file__).resolve().parents[1]


def run(source, *args, tz="America/New_York", fmt="json"):
    return subprocess.run(
        [sys.executable, str(PROJECT / "clock_fold.py"), "-", "--tz", tz, "--format", fmt, *args],
        input=source, text=True, capture_output=True,
    )


class AuditTests(unittest.TestCase):
    def audit(self, source, *args, **kwargs):
        result = run(source, *args, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_overnight_with_triple_collision_has_distinct_excess_and_contested(self):
        result = self.audit((PROJECT / "examples/night-desk.org").read_text())
        total = result["totals"]
        self.assertEqual(total, dict(worked=270, logged=310, exclusive=240, contested=30, excess=40))
        self.assertEqual([d["worked"] for d in result["days"]], [30, 240])
        triple, = [s for s in result["segments"] if len(s["lines"]) == 3]
        self.assertEqual(triple["lines"], [5, 8, 10])
        self.assertEqual(triple["seconds"], 600)
        first = result["entries"][0]
        self.assertEqual((first["path"], first["exclusive"], first["contested"]), (["Newsroom", "Night desk"], 210, 30))
        self.assertEqual([d["code"] for d in result["diagnostics"]], ["open", "ambiguous"])

    def test_repeated_hour_can_be_resolved_for_the_whole_audit(self):
        src = "* Shift\nCLOCK: [2024-11-03 Sun 01:30]--[2024-11-03 Sun 02:30]"
        self.assertEqual(self.audit(src)["totals"]["worked"], 0)
        self.assertEqual(self.audit(src, "--fold", "earlier")["totals"]["worked"], 120)
        self.assertEqual(self.audit(src, "--fold", "later")["totals"]["worked"], 60)

    def test_nonexistent_start_and_stale_duration(self):
        src = "* Desk\nCLOCK: [2024-03-10 Sun 02:05]--[2024-03-10 Sun 03:05]\nCLOCK: [2024-03-10 Sun 01:30]--[2024-03-10 Sun 03:30] => 2:00"
        r = self.audit(src, "--fold", "earlier")
        self.assertEqual(r["totals"]["worked"], 60)
        self.assertEqual([d["code"] for d in r["diagnostics"]], ["nonexistent", "duration-mismatch"])

    def test_skipped_calendar_date(self):
        src = "* Desk\nCLOCK: [2011-12-29 Thu 23:30]--[2011-12-31 Sat 00:30]"
        self.assertEqual([(v["day"], v["worked"]) for v in self.audit(src, tz="Pacific/Apia")["days"]],
                         [("2011-12-29", 30), ("2011-12-31", 30)])

    def test_midnight_rolls_back_to_previous_date(self):
        src = "* Desk\nCLOCK: [1988-10-29 Sat 21:30]--[1988-10-30 Sun 02:00]"
        days = self.audit(src, tz="America/Goose_Bay")["days"]
        self.assertEqual([(d["day"], d["worked"]) for d in days], [("1988-10-29", 269), ("1988-10-30", 121)])

    def test_adjacent_and_duplicate_clocks(self):
        src = "* Desk\nCLOCK: [2024-01-01 12:00]--[2024-01-01 12:15]\nCLOCK: [2024-01-01 12:00]--[2024-01-01 12:15]\nCLOCK: [2024-01-01 12:15]--[2024-01-01 12:35]"
        r = self.audit(src)
        self.assertEqual(r["totals"], dict(worked=35, logged=50, exclusive=20, contested=15, excess=15))
        self.assertEqual([s["lines"] for s in r["segments"]], [[2, 3], [4]])

    def test_format_error_reversed_and_non_clock_context(self):
        src = """* COMMENT ignore
** Ignore
CLOCK: [2024-05-10 10:00]--[2024-05-10 11:00]
* Active
#+begin_src org
CLOCK: [2024-05-10 10:00]--[2024-05-10 11:00]
#+end_src
CLOCK: broken
CLOCK: [2024-05-10 11:00]--[2024-05-10 10:00]
CLOCK: [2024-02-31 09:00]--[2024-05-10 10:00]"""
        r = self.audit(src)
        self.assertEqual([(d["line"], d["code"]) for d in r["diagnostics"]],
                         [(8, "syntax"), (9, "nonpositive"), (10, "invalid-time")])
        self.assertEqual(r["totals"]["worked"], 0)

    def test_csv_and_bad_timezone(self):
        src = "* Desk\nCLOCK: [2024-05-10 23:59]--[2024-05-11 00:01]"
        result = run(src, fmt="csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual([v["worked"] for v in rows], ["1", "1"])
        self.assertNotEqual(run(src, tz="Moon/Crater").returncode, 0)
        self.assertNotEqual(run(src, tz="/etc/UTC").returncode, 0)
