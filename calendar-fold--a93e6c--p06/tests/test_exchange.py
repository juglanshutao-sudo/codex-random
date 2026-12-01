from dataclasses import replace
from pathlib import Path
import unittest

from exchange import records, encode, decode, differences
from roster import conflicts, expand, read_plan, InputError


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.plan = read_plan(Path(__file__).resolve().parents[1] / "examples" / "autumn.json")

    def test_fall_policy_changes_overlap(self):
        early = list(conflicts(expand(self.plan)))
        late = list(conflicts(expand(replace(self.plan, fold="late"))))
        self.assertEqual([c.start.day for c in early], [10])
        self.assertEqual([c.start.day for c in late], [3, 10])
        self.assertEqual((late[0].end - late[0].start).total_seconds(), 900)

    def test_roundtrip_and_tampering(self):
        rule = replace(self.plan.rules[0], title="=秋，夜, " + "ä" * 55 + ";交接")
        expected = records(expand(replace(self.plan, rules=(rule,))))
        for fmt in ("ics", "csv"):
            body = encode(expected, fmt)
            self.assertEqual(decode(body, fmt), expected)
            changed = body.replace("Desk 7", "Desk 8")
            self.assertIn("resource", str(differences(expected, decode(changed, fmt))))
            if fmt == "ics":
                self.assertLessEqual(max(map(len, body.encode().splitlines())), 75)

    def test_malformed(self):
        for fmt, bad in [("csv", "a,b\nfoo,bar"), ("ics", "BEGIN:VCALENDAR\r\n")]:
            with self.assertRaises(InputError):
                decode(bad, fmt)
