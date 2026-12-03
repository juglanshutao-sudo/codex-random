from pathlib import Path
import tempfile
import unittest
from benchmark import cascade, run
from routing import Reach


class PublishedRun(unittest.TestCase):
    def test_cascade_translates_one_sample_per_stage(self):
        for count in (1, 2, 3, 4):
            q, _ = cascade([3, 3, 9, 0, 7, 4, 4, 4, 4], Reach(1, .5, 1), count)
            self.assertEqual(q, [3]*count + [3,3,9,0,7,4,4,4,4][:-count])

    def test_published_hydrograph(self):
        with tempfile.TemporaryDirectory() as tmp:
            scores = run(Path(tmp), "21.558", ".018", [1,2,3,4])
            self.assertEqual([r["every_stage_positive"] for r in scores], [True, True, True, False])
            self.assertTrue(all(abs(r["window_budget_residual_m3"]) < 1e-6 for r in scores))
            two = scores[1]
            self.assertLess(two["max_abs_diff_hec1_cfs"], 4.1)
            self.assertEqual(two["observed_peak_h"], 72)
            self.assertEqual(two["observed_peak_cfs"], 29100)
            self.assertLess(two["rmse_observed_cfs"], scores[0]["rmse_observed_cfs"])
