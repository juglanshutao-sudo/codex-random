"""Regression tests for an exact tie and the reviewers' held-out original draws."""
import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np
from calibrate import literal_scores, matched_flags


class MatchedMean(unittest.TestCase):
    def test_exact_boundary_and_just_below(self):
        near = np.nextafter(2.5, 0)
        x = np.array([[0,0,0,0,2.5],[0,0,0,0,near]])
        inside, outside = literal_scores(x)
        a, b, count = matched_flags(x,inside,outside,2)
        self.assertTrue(count >= 2)
        self.assertEqual(a[:,-1].tolist(), [True,False])
        np.testing.assert_array_equal(a,b)

    def test_review_counts_for_original_draws(self):
        file = Path(__file__).resolve().parent/"evidence/v2/calibration/decisions.csv"
        with file.open() as source:
            rows=list(csv.DictReader(source))
        expected={"match_original":[2530,13968,19400,2530],"normal_null_alpha":[5059,19111,27543,5059]}
        for rule,counts in expected.items():
            selected=[r for r in rows if r["rule"]==rule]
            self.assertEqual(sum(int(r["n_decisions"]) for r in selected),5200000)
            self.assertTrue(all(int(r["disagree"])==0 for r in selected))
            self.assertEqual([int(r["n_in"]) for r in selected if r["n"]=="5"],counts)


if __name__=="__main__":
    unittest.main(verbosity=2)
