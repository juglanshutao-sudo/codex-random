import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from alarm_time import duration, repeat_times, stamp, AuditError


class TimeMath(unittest.TestCase):
    def test_end_relative_sequence(self):
        end = datetime.fromisoformat("2025-09-18T12:00:00+00:00")
        first = duration("-PT5M").apply(end)
        self.assertEqual([stamp(t) for t in repeat_times(first, duration("PT2M"), 2)],
                         ["2025-09-18T11:55:00Z", "2025-09-18T11:57:00Z", "2025-09-18T11:59:00Z"])

    def test_day_and_clock_across_dst(self):
        event = datetime(2025, 3, 9, 9, tzinfo=ZoneInfo("America/New_York"))
        self.assertEqual(stamp(duration("-P1D").apply(event)), "2025-03-08T14:00:00Z")
        self.assertEqual(stamp(duration("-PT24H").apply(event)), "2025-03-08T13:00:00Z")

    def test_invalid_spans(self):
        for raw in ["P", "-PT", "P1DT", "P1W1D", "P1M", "PT1.25M"]:
            with self.subTest(raw=raw), self.assertRaises(AuditError):
                duration(raw)
