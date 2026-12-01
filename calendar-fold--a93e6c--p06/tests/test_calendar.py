from datetime import datetime
import unittest

from roster import resolve_time


class TransitionTest(unittest.TestCase):
    def resolve(self, local, zone, gap="shift", fold="early"):
        return resolve_time(datetime.fromisoformat(local), zone, gap, fold)

    def test_fold(self):
        args = ("2024-11-03T01:30", "America/New_York")
        first = self.resolve(*args)
        second = self.resolve(*args, fold="late")
        self.assertEqual([c.strftime("%H:%M") for c in first.candidates], ["05:30", "06:30"])
        self.assertEqual((second.start - first.start).total_seconds(), 3600)

    def test_gap(self):
        args = ("2024-03-10T02:15", "America/Chicago")
        self.assertIsNone(self.resolve(*args, gap="skip").start)
        self.assertEqual(self.resolve(*args).start.strftime("%H:%M"), "08:15")

    def test_half_hour_jump(self):
        result = self.resolve("2024-10-06T02:15", "Australia/Lord_Howe")
        self.assertEqual(result.adjusted.strftime("%H:%M"), "02:45")
