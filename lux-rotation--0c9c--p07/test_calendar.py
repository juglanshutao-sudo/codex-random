import json
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from gallery_calendar import WeeklyHours
from lux import reconcile

EX = Path(__file__).parent / "examples"


class Calendar(unittest.TestCase):
    def test_weekly_equivalent_to_explicit_split_day(self):
        for filename in ("weekly.json","rotation.json"):
            with (EX/filename).open() as f:
                report = reconcile(json.load(f),EX/"gallery.csv")
            if filename == "weekly.json":
                weekly = report
        self.assertEqual(weekly,report)

    def test_holiday_closure_and_evening_exception(self):
        weekly = WeeklyHours({"weekly":{"mon":[["09:00","17:00"]],"tue":[["09:00","17:00"]]},
                              "overrides":{"2026-12-07":[],"2026-12-08":[["18:00","24:00"]]}},ZoneInfo("UTC"))
        edges = weekly.edges(datetime.fromisoformat("2026-12-07T00:00Z"),datetime.fromisoformat("2026-12-09T00:00Z"))
        self.assertEqual([t.isoformat() for t in edges],["2026-12-08T18:00:00+00:00","2026-12-09T00:00:00+00:00"])

    def test_dst_needs_unambiguous_wall_boundary(self):
        tz = ZoneInfo("Europe/Paris")
        day0 = datetime.fromisoformat("2026-10-25T00:00+02:00")
        day1 = datetime.fromisoformat("2026-10-26T00:00+01:00")
        weekly = WeeklyHours({"weekly":{"sun":[["02:30","04:00"]]}},tz)
        with self.assertRaisesRegex(ValueError,"ambiguous"):
            weekly.edges(day0,day1)
        explicit = WeeklyHours({"weekly":{},"overrides":{"2026-10-25":[["02:30+02:00","02:30+01:00"]]}},tz)
        a,b = explicit.edges(day0,day1)
        self.assertEqual((b-a).total_seconds(),3600)
        spring = WeeklyHours({"weekly":{"sun":[["02:30","04:00"]]}},tz)
        with self.assertRaisesRegex(ValueError,"nonexistent"):
            spring.edges(datetime.fromisoformat("2026-03-29T00:00+01:00"),datetime.fromisoformat("2026-03-30T00:00+02:00"))
