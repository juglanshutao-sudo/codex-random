import copy
from pathlib import Path
import tempfile
import unittest

from model import matching, verify_matching
from study import run


class ReviewRegressions(unittest.TestCase):
    def test_malformed_certificates_report_false(self):
        pairs = [(0, 1)] * 3
        for wrong in (None, {}, [], 1, {"layout": []}):
            self.assertFalse(verify_matching(pairs, wrong))
        for field, wrong in (("layout", [False, True, None]), ("layout", [1, [], None]),
                             ("maximum_placed", 2.0), ("feasible", 0),
                             ("hall_obstructions", [{}]), ("hall_obstructions", None)):
            result = matching(pairs)
            result[field] = wrong
            self.assertFalse(verify_matching(pairs, result))
        for field, wrong in (("keys", []), ("keys", [0, True, 2]), ("keys", [[], 0]),
                             ("slots", [False, True]), ("slots", None), ("deficit", 1.0),
                             ("deficit", True)):
            result = matching(pairs)
            result["hall_obstructions"][0][field] = copy.deepcopy(wrong)
            self.assertFalse(verify_matching(pairs, result))

    def test_single_stream_and_zero_feasible_denominator(self):
        import csv
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            result = run(out, 64, [48, 64, 80, 256], [2, 8], 1, 47017)
            self.assertEqual(result["run_type"], "custom_configuration")
            for stat in result["hypotheses"].values():
                self.assertIsNone(stat["paired_95_percentile"])
                self.assertEqual(stat["interval_status"], "insufficient_independent_trials")
            with (out / "load-curves.csv").open() as file:
                last = list(csv.DictReader(file))[-1]
            self.assertEqual(last["feasible_full"], "0")
            self.assertEqual(last["miss_rate_given_feasible"], "")
