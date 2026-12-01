import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path

from calendar_fold import main
from exchange import decode, encode, records
from roster import InputError, expand, read_plan

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class PolicyDelta(unittest.TestCase):
    def cli(self, *args):
        stream = io.StringIO()
        with redirect_stdout(stream):
            self.assertEqual(main(args), 0)
        return stream.getvalue()

    def test_csv_requires_the_writer_representation(self):
        plan = read_plan(EXAMPLES / "autumn.json")
        for title in ("=1+1", "'Desk", "Desk"):
            rule = replace(plan.rules[0], title=title)
            rows = records(expand(replace(plan, rules=(rule,))))
            body = encode(rows, "csv")
            self.assertEqual(decode(body, "csv"), rows)
            if title == "=1+1":
                with self.assertRaises(InputError):
                    decode(body.replace("'=1+1", "=1+1"), "csv")
            if title == "Desk":
                with self.assertRaises(InputError):
                    decode(body.replace(",Desk,", ",'Desk,"), "csv")

    def test_historical_subminute_gap_and_overlap(self):
        plan = json.loads((EXAMPLES / "autumn.json").read_text())
        plan.update({"from": "1972-01-07", "through": "1972-01-07", "gap": "shift"})
        for rule, zone, at in zip(plan["rules"], ["Africa/Monrovia", "Etc/UTC"], ["00:00", "00:45"]):
            rule.update(weekday=5, zone=zone, at=at, minutes=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            path.write_text(json.dumps(plan))
            report = self.cli("audit", str(path))
            self.assertIn("gap +44m30s", report)
            self.assertIn("00:44:30", report)
            self.assertIn("(30s)", report)

    def test_changed_policy_reports_only_changed_intersections(self):
        path = str(EXAMPLES / "autumn.json")
        diff = self.cli("compare", path, "--fold", "late")
        self.assertIn("2024-11-03T06:30:00Z", diff)
        self.assertIn("2024-11-03T06:45:00Z", diff)
        self.assertIn("1 changed instance", diff)
        self.assertIn("1 changed conflict", diff)
        self.assertNotIn("2024-11-10T", diff)
        same = self.cli("compare", path)
        self.assertIn("0 changed instances", same)
        self.assertIn("0 changed conflicts", same)
