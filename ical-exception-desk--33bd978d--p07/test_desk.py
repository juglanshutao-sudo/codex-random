from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo
import unittest

from desk import compare, expand

ROOT = Path(__file__).parent
NY = ZoneInfo("America/New_York")


class ImportRehearsal(unittest.TestCase):
    def test_original_key_across_dst_and_utc_rewrite(self):
        records = compare(ROOT/"examples/before.ics", ROOT/"examples/after.ics",
                          date(2026,3,1), date(2026,4,12), NY, True)
        changed = [r for r in records if r["change"] != "unchanged"]
        self.assertEqual(len(changed), 3)
        self.assertEqual(len([r for r in records if r["uid"]=="closure@example.org"]), 1)
        move = next(r for r in changed if r["change"]=="retimed")
        self.assertEqual(move["original"], "2026-03-09T13:00:00Z")
        self.assertEqual(move["before"]["start"], "2026-03-10T15:00:00Z")
        self.assertEqual(move["after"]["start"], "2026-03-10T15:30:00Z")
        self.assertEqual({r["change"] for r in changed}, {"retimed","restored"})

    def test_real_google_export(self):
        result=expand(ROOT/"examples/google-export.ics",date(2024,10,1), date(2024,11,1), NY)
        self.assertEqual(len(result),1)

    def test_identical_sources_empty_delta(self):
        src=ROOT/"examples/before.ics"
        self.assertEqual(compare(src,src,date(2026,3,1), date(2026,4,12), NY,False),[])

class WindowBoundary(unittest.TestCase):
    def test_move_into_window_pairs_with_original_outside_it(self):
        from tempfile import TemporaryDirectory
        master = ("BEGIN:VEVENT\nUID:edge\nDTSTAMP:20260101T000000Z\n"
                  "DTSTART:20260401T100000Z\nDTEND:20260401T110000Z\n"
                  "RRULE:FREQ=DAILY;COUNT=3\nEND:VEVENT\n")
        override = ("BEGIN:VEVENT\nUID:edge\nDTSTAMP:20260101T000000Z\n"
                    "RECURRENCE-ID:20260402T100000Z\n"
                    "DTSTART:20260320T100000Z\nDTEND:20260320T110000Z\nEND:VEVENT\n")
        with TemporaryDirectory() as td:
            a,b=Path(td)/'old.ics',Path(td)/'new.ics'
            for path, event in ((a,master),(b,master+override)):
                path.write_text("BEGIN:VCALENDAR\nVERSION:2.0\n"+event+"END:VCALENDAR\n")
            rows=compare(a,b,date(2026,3,1),date(2026,4,1),NY)
            self.assertEqual([r["change"] for r in rows],["retimed"])
            self.assertEqual(rows[0]["before"]["start"],"2026-04-02T10:00:00Z")
            self.assertEqual(compare(b,a,date(2026,3,1),date(2026,4,1),NY)[0]["change"], "retimed")
