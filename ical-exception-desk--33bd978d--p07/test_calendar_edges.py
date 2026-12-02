"""Public-API regression cases for the reviewed calendar migration semantics."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zoneinfo import ZoneInfo

from desk import compare, expand

NY = ZoneInfo('America/New_York')
FIRST, STOP = date(2026, 3, 1), date(2026, 3, 15)


def event(*lines):
    return '\n'.join(('BEGIN:VEVENT', 'UID:rounds', 'DTSTAMP:20260210T160000Z', *lines, 'END:VEVENT'))


class CalendarEdges(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def calendar(self, name, *events):
        path = self.directory/name
        body = '\n'.join(('BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Test//EN', *events, 'END:VCALENDAR', ''))
        path.write_bytes(body.replace('\n', '\r\n').encode())
        return path

    def test_missing_hour_does_not_consume_count(self):
        p = self.calendar('a.ics', event('DTSTART;TZID=America/New_York:20260307T023000', 'RRULE:FREQ=DAILY;COUNT=3'))
        self.assertEqual([k[1] for k in expand(p,FIRST,STOP,NY)],
                         ['2026-03-07T07:30:00Z', '2026-03-09T06:30:00Z', '2026-03-10T06:30:00Z'])

    def test_march_fifth_moves_into_ninth_in_both_directions(self):
        master = event('DTSTART;TZID=America/New_York:20260301T090000', 'RRULE:FREQ=DAILY;COUNT=20')
        moved = event('RECURRENCE-ID;TZID=America/New_York:20260305T090000', 'DTSTART;TZID=America/New_York:20260309T113000')
        old, new = self.calendar('a.ics', master), self.calendar('b.ics', master, moved)
        for a,b in ((old,new), (new,old)):
            rows = compare(a,b,date(2026,3,9),date(2026,3,10),NY)
            self.assertEqual([(r['original'],r['change']) for r in rows], [('2026-03-05T14:00:00Z','retimed')])
            self.assertTrue(rows[0]['before'] and rows[0]['after'])

    def test_unresolvable_timezone_in_date_lists(self):
        for kind in ('EXDATE', 'RDATE'):
            with self.subTest(kind=kind):
                path = self.calendar('bad.ics', event('DTSTART:20260307T170000Z', f'{kind};TZID=Mars/Olympus:20260309T090000'))
                with self.assertRaisesRegex(ValueError, 'unresolved TZID'):
                    expand(path,FIRST,STOP,NY)

    def test_exact_dtend_and_nominal_duration_keep_distinct_semantics(self):
        for end, expected in [('DTEND;TZID=America/New_York:20260308T120000','2026-03-09T15:00:00Z'),
                              ('DURATION:P1D','2026-03-09T16:00:00Z')]:
            with self.subTest(end=end):
                p = self.calendar('a.ics', event('DTSTART;TZID=America/New_York:20260307T120000',end,'RRULE:FREQ=DAILY;COUNT=2'))
                self.assertEqual(expand(p,FIRST,STOP,NY)['rounds','2026-03-08T16:00:00Z']['end'],expected)

    def test_duration_preserves_explicit_units_at_spring_transition(self):
        for duration, expected in [('PT24H','2026-03-08T17:00:00Z'),('P1D','2026-03-08T16:00:00Z'),
                                   ('PT26H','2026-03-08T19:00:00Z'),('P1DT2H','2026-03-08T18:00:00Z')]:
            with self.subTest(duration=duration):
                p = self.calendar('duration.ics', event('DTSTART;TZID=America/New_York:20260307T120000','DURATION:'+duration))
                self.assertEqual(expand(p,FIRST,STOP,NY)['rounds','2026-03-07T17:00:00Z']['end'],expected)

    def test_rdate_and_exdate_join_as_a_set(self):
        p = self.calendar('dates.ics', event('DTSTART;TZID=America/New_York:20260302T090000',
            'RRULE:FREQ=WEEKLY;COUNT=2','RDATE:20260309T130000Z,20260312T130000Z','EXDATE:20260309T130000Z'))
        rows = expand(p,FIRST,STOP,NY)
        self.assertEqual(len(rows),3)
        self.assertEqual(rows['rounds','2026-03-09T13:00:00Z']['state'],'excluded')
        self.assertEqual(rows['rounds','2026-03-12T13:00:00Z']['state'],'scheduled')
