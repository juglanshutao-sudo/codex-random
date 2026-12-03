import copy
import csv
import io
import json
import unittest
from pathlib import Path

from policy_diff import compare_reports
from test_isobars import run


class PolicyComparison(unittest.TestCase):
    def test_reproduce_published_audit(self):
        out = io.StringIO()
        baseline = json.loads(Path("evidence/comparison.json").read_text())
        compare_reports(baseline, run(gap=5), out)
        self.assertEqual(out.getvalue(), Path("evidence/gap-policy.tsv").read_text())
        changes = [row["change"] for row in csv.DictReader(io.StringIO(out.getvalue()), delimiter="\t")]
        self.assertEqual(changes.count("withheld"), 2)
        altered = copy.deepcopy(baseline)
        altered["sources"][0]["sha256"] = "changed"
        with self.assertRaisesRegex(ValueError, "digests"):
            compare_reports(baseline, altered, io.StringIO())
        altered = copy.deepcopy(baseline)
        altered["pairs"][0]["rows"].pop()
        with self.assertRaisesRegex(ValueError, "same profiles"):
            compare_reports(baseline, altered, io.StringIO())
