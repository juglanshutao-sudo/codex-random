import json
import unittest

from test_almanac import cli


class CalendarRoundTests(unittest.TestCase):
    def test_documented_dates(self):
        for tzolkin, haab, expected in [
                ("4 Ajaw", "18 Sek", "1969-07-20"),
                ("3 Kawak", "2 K’ank’in", "2012-12-20"),
                ("4 Ajaw", "3 Kankin", "2012-12-21")]:
            p = cli("--round", tzolkin, haab, "--from", expected, "--to", expected, "--json")
            self.assertEqual(p.returncode, 0, p.stderr)
            out = json.loads(p.stdout)
            self.assertEqual(out["calendar_round"], {"tzolkin": tzolkin, "haab": haab})
            self.assertEqual((out["count"], out["period"], out["first"]["date"]), ("1", "18980", expected))

    def test_name_validation_and_wayeb(self):
        for tzolkin, haab in [("0 Ajaw", "0 Pop"), ("12 Ax", "0 Pop"),
                             ("13 Imix", "5 Wayeb"), ("13 Imix", "20 Mak"),
                             ("13 Imix", "4 Wayeb\n")]:
            p = cli("--round", tzolkin, haab, "--from", "0", "--to", "1")
            self.assertEqual(p.returncode, 2)
            self.assertFalse(p.stdout)
        valid = cli("--round", "13 imix", "4 wayeb", "--from", "-19800", "--to", "19800")
        self.assertEqual(valid.returncode, 0)

    def test_named_conflict(self):
        p = cli("--round", "4 AJAW", "4 K'ank'in", "--from", "-1", "--to", "1", "--json")
        self.assertEqual(p.returncode, 0)
        w = json.loads(p.stdout)["witness"]
        self.assertEqual((w["left"]["at"], w["right"]["at"]), ("4 AJAW", "4 K'ank'in"))
        self.assertEqual((w["gcd"], w["remainder"]), ("5", "1"))

    def test_requires_exactly_one_source(self):
        for args in [[], ["examples/workshop.json", "--round", "4 Ajaw", "3 Kankin"]]:
            self.assertEqual(cli(*args, "--from", "0", "--to", "1").returncode, 2)
