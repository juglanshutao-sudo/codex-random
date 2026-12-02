import csv
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from almanac import apex_records, describe
from dynamics import Case


class ReboundApexTests(unittest.TestCase):
    def test_cli_delayed_peak_and_horizon(self):
        with tempfile.TemporaryDirectory() as tmp:
            cli = Path(__file__).resolve().parents[1] / "almanac.py"
            subprocess.run([sys.executable, cli, "case", "--height", ".5", "--gravity", "1",
                            "--restitution", ".5", "--step", ".06", "--out", tmp],
                           check=True, capture_output=True)
            with (Path(tmp) / "apexes.csv").open() as f:
                rows = list(csv.DictReader(f))
            with (Path(tmp) / "events.csv").open() as f:
                events = list(csv.DictReader(f))
        self.assertEqual([(r["method"], r["index"]) for r in rows],
                         [(r["method"], r["index"]) for r in events])
        first = next(r for r in rows if r["method"] == "projected")
        self.assertEqual(Decimal(first["nominal_apex_height_m"]), Decimal(".13005"))
        self.assertEqual(Decimal(first["oracle_ordinal_apex_height_m"]), Decimal(".125"))
        self.assertEqual(Decimal(first["apex_height_error_m"]), Decimal(".00505"))
        self.assertEqual(rows[-1]["apex_within_horizon"], "False")
        self.assertEqual(rows[-1]["status"], "post_rest_chatter")
        self.assertEqual(rows[-1]["oracle_ordinal_apex_height_m"], "")

    def test_no_bounce_no_peak(self):
        case = Case(1, 2, 0, .3)
        _, events = describe("rest", case)
        rows = list(apex_records(case, events))
        self.assertEqual(len(rows), 2)
        for r in rows:
            self.assertEqual(r["status"], "rest_at_impact")
            self.assertIsNone(r["nominal_apex_height_m"])
            self.assertIsNone(r["apex_height_error_m"])
        self.assertEqual(list(apex_records(case, [])), [])

    def test_extreme_gravity_and_tiny_restitution(self):
        case = Case(.001, 1e308, .5, 1e-156)
        _, events = describe("extreme", case)
        first = next(apex_records(case, events))
        self.assertLess(abs(first["nominal_apex_height_m"] - Decimal(".00025")), Decimal("1e-18"))
        self.assertEqual(first["oracle_ordinal_apex_height_m"], Decimal(".00025"))
        self.assertLess(first["time_from_hit_to_apex_s"], Decimal("1e-155"))
        tiny = Case(.5, 1, 1e-200, .125)
        _, events = describe("tiny", tiny)
        self.assertEqual(events[0]["energy_j"], 0.)
        first = next(apex_records(tiny, events))
        self.assertEqual(first["nominal_apex_height_m"], Decimal("5e-401"))
        self.assertEqual(first["apex_height_error_m"], Decimal(0))
