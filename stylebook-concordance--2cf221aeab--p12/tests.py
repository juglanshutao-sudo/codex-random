import datetime
import unittest
from calendar_days import Date, from_day, day_number
from concordance import interpret


class Contract(unittest.TestCase):
    def single(self, label, profile="england", policy="civil"):
        return interpret(label, profile, policy)["alternatives"][0]["first"]

    def test_reference(self):
        self.assertEqual(self.single("1731/32-02-11")["gregorian"], "1732-02-22")

    def test_gap_and_short_year(self):
        for d in ["1751-03-24", "1752-09-03", "1752-09-13", "1751/52-01-01"]:
            with self.assertRaises(ValueError):
                self.single(d)
        self.assertEqual(self.single("1751-03-25")["jan_numbered"], "1751-03-25")
        self.assertEqual(self.single("1752-01-01")["jan_numbered"], "1752-01-01")
        self.assertEqual(self.single("1752-09-14")["day_number"]-self.single("1752-09-02")["day_number"],1)

    def test_julian_century_and_ambiguity(self):
        self.assertEqual(self.single("1700-02-29","julian","jan1")["gregorian"], "1700-03-11")
        with self.assertRaises(ValueError):
            self.single("1700-02-29","gregorian","jan1")
        a = interpret("1699-02-11..1699-02-13", "julian", "unknown")["alternatives"]
        self.assertEqual([s["inclusive_days"] for s in a], [3,3])
        self.assertEqual(len(interpret("1699-06-03","julian","unknown")["alternatives"]), 1)

    def test_invalid(self):
        for label in ["1731/35-01-05","1731/32-04-09","1752-12-06..1752-12-05","1731-00-20","1732-02-30"]:
            with self.assertRaises(ValueError):
                self.single(label)

    def test_ordinal_oracle(self):
        start = datetime.date(1500,1,1)
        for offset in range(0,219145,13):
            dt = start + datetime.timedelta(days=offset)
            reference = dt.toordinal()+1721425
            self.assertEqual(day_number(Date(dt.year,dt.month,dt.day),"gregorian"), reference)
            for profile in ("julian","gregorian"):
                self.assertEqual(day_number(from_day(reference,profile),profile),reference)


if __name__ == "__main__":
    unittest.main()
