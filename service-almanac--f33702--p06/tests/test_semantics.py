import unittest
from datetime import date
from zoneinfo import ZoneInfo

from semantics import Window, civil_ranges, service_on


class TimetableSemantics(unittest.TestCase):
    def test_passenger_midnight_and_clock_changes(self):
        ny = ZoneInfo("America/New_York")
        spring = date(2025, 3, 9)
        self.assertEqual(civil_ranges(spring, spring, ny), ((3600, 86400),))
        autumn = date(2025, 11, 2)
        self.assertEqual(civil_ranges(autumn, autumn, ny), ((-3600, 86400),))
        brisbane = ZoneInfo("Australia/Brisbane")
        self.assertEqual(civil_ranges(date(2026, 12, 24),date(2026, 12, 25),brisbane), ((86400, 172800),))

    def test_exclusive_end_and_unknown_phase(self):
        exact = Window(86390, 87001, 300, 'scheduled')
        self.assertEqual(exact.count(), (3,3))
        self.assertEqual(exact.count(86400,172800), (2,2))
        unknown = Window(86390, 87001, 300, 'headway')
        self.assertEqual(unknown.count(), (2,3))
        self.assertEqual(unknown.count(86400,172800), (2,3))
        self.assertEqual(Window(0,600,300,'scheduled').count(), (2,2))

    def test_exception_precedence_and_dates_only(self):
        friday = date(2026,12,25)
        rules={'ordinary':(friday, friday, (0,0,0,0,1,0,0))}
        overrides={friday:{'ordinary':2,'holiday':1}}
        self.assertEqual(service_on(friday,rules,overrides), {'ordinary':'removed','holiday':'added'})
        self.assertEqual(service_on(friday,{},overrides), {'ordinary':'removed','holiday':'added'})
