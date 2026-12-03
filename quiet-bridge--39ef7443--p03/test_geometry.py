import unittest
from geometry import inspect
from quietbridge import Transform


class GeometryTests(unittest.TestCase):
    def test_endpoints_and_alignment(self):
        gaussian=Transform(128,32,"gaussian")
        hann=Transform(128,32,"hann")
        # Left pulse at sample 384, first sample of frame 448. Its right
        # neighbor at 511 is the final sample of that same frame.
        for tr,expected in [(gaussian,1),(hann,0)]:
            r=inspect(tr,127,0,.03)
            self.assertEqual(r["shared_frames"],expected)
            self.assertEqual(r["exact_equal"],1-expected)
            self.assertEqual(r["changed_frames"],expected)
        self.assertEqual(inspect(gaussian,127,1,.03)["exact_equal"],1)

    def test_actual_window_counts_explain_observed_differences(self):
        for kind in ("gaussian","hann"):
            tr=Transform(128,16,kind)
            for dx in [40,100,119,125,128,140]:
                for pos in [0,5,15]:
                    r=inspect(tr,dx,pos,.03)
                    self.assertEqual(r["shared_frames"],r["changed_frames"])
                    self.assertEqual(r["exact_equal"],r["shared_frames"]==0)
        with self.assertRaises(ValueError):
            inspect(tr,128,16,.03)
