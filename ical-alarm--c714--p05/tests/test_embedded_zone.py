import tempfile
import unittest
from pathlib import Path
from ics_input import read_export


def with_zone(event_time, extra="", rule="FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU"):
    return f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Audit//Test//EN
BEGIN:VTIMEZONE
TZID:UTC
BEGIN:DAYLIGHT
DTSTART:20240331T020000
TZOFFSETFROM:+0100
TZOFFSETTO:+0200
RRULE:{rule}
END:DAYLIGHT
BEGIN:STANDARD
DTSTART:20241027T030000
TZOFFSETFROM:+0200
TZOFFSETTO:+0100
RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU
END:STANDARD
END:VTIMEZONE
BEGIN:VEVENT
UID:test
DTSTAMP:20250101T000000Z
DTSTART;TZID=UTC:{event_time}
BEGIN:VALARM
ACTION:DISPLAY
DESCRIPTION:test
TRIGGER:{extra or 'PT0S'}
END:VALARM
END:VEVENT
END:VCALENDAR
"""


class EmbeddedZoneTests(unittest.TestCase):
    def schedule(self, *args, **kwargs):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "fixture.ics"
            path.write_text(with_zone(*args, **kwargs))
            return read_export(path, None)

    def test_embedded_rules_override_same_named_system_zone(self):
        s, ex = self.schedule("20550601T130000")
        self.assertEqual(ex, {})
        self.assertEqual(s["test"]["start_utc"], "2055-06-01T11:00:00Z")

    def test_local_gap_and_fold_use_first_offset(self):
        for local, utc in [("20250330T023000", "2025-03-30T01:30:00Z"),
                           ("20251026T023000", "2025-10-26T00:30:00Z")]:
            with self.subTest(local=local):
                s, ex = self.schedule(local)
                self.assertFalse(ex)
                self.assertEqual(s["test"]["firings"][0][0], utc)

    def test_elapsed_time_enters_second_hour_at_fall_fold(self):
        s, ex = self.schedule("20251026T023000", "PT1H")
        self.assertEqual(s["test"]["firings"][0][0], "2025-10-26T01:30:00Z")

    def test_unsupported_rules_exclude_with_reason(self):
        s, ex = self.schedule("20300330T020000", rule="FREQ=MONTHLY;BYMONTHDAY=9")
        self.assertEqual(s, {})
        self.assertIn("unsupported VTIMEZONE RRULE", ex["test"])
