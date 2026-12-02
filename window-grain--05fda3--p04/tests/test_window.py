import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v0_check import midpoint_variance, small_disk_variance
from window_grain import check_radii, count_windows, draw_maps, read_points, summarize


class WindowTests(unittest.TestCase):
    def test_periodic_seam_and_clipping(self):
        points = np.array([[.96875, .5], [.03125, .5], [.5, .5]])
        centers = np.array([[0, .5], [.5, .5]])
        np.testing.assert_array_equal(count_windows(points, centers, [.03125,.5], True), [[2,3],[1,3]])
        np.testing.assert_array_equal(count_windows(points, centers, [.03125,.5], False), [[1,2],[1,3]])

    def test_torus_shift_invariance_and_nine_tile_count(self):
        rng = np.random.default_rng(72)
        pts, ctr = rng.random((44, 2)), rng.random((69, 2))
        rr = [.12, .2499, .47, .5]
        reference = np.zeros((len(ctr), len(rr)), dtype=int)
        for i in range(-1, 2):
            for j in range(-1, 2):
                distance = np.linalg.norm(ctr[:, None] - (pts + [i,j]), axis=2)
                reference += np.column_stack([(distance <= r).sum(axis=1) for r in rr])
        actual = count_windows(pts, ctr, rr, True)
        np.testing.assert_array_equal(actual, reference)
        np.testing.assert_array_equal(actual, count_windows((pts+.87)%1, (ctr+.87)%1, rr, True))

    def test_single_point_and_seam_lens(self):
        r = .173
        p = math.pi*r*r
        self.assertAlmostEqual(small_disk_variance([[.04,.5]], r), p*(1-p))
        seam = np.array([[.03,.23],[.91,.23],[.53,.72]])
        self.assertAlmostEqual(small_disk_variance(seam, .11), midpoint_variance(seam,.11,360), delta=.001)

    def test_model_sizes_zero_jitter(self):
        (uniform, lattice), rng = draw_maps(5, 0, 41769, 0)
        self.assertEqual(uniform.shape, (25,2))
        shifted = ((lattice - lattice[0])*5)
        np.testing.assert_allclose(shifted, np.rint(shifted), atol=1e-12)
        self.assertTrue(((lattice>=0) & (lattice<1)).all())

    def test_rejects_bad_inputs(self):
        for value in [0, -.1, .50001, math.nan, math.inf]:
            with self.assertRaises(ValueError):
                check_radii([value])
        with self.assertRaises(ValueError):
            small_disk_variance([[.1,.2]], .25)
        for content in ["x,y\n", "x,y\n1,0\n", "x,y\nNaN,0\n", "lon,lat\n.4,.5\n"]:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"sample.csv"
                path.write_text(content)
                with self.assertRaises(ValueError):
                    read_points(path)

    def test_summary_keeps_groups_as_replicates(self):
        raw = np.zeros((2,2,2,2,2,1))
        # For the uniform model set batch sample variances to 0,2 and 2,8.
        raw[0,0,0,1,1,0] = 2
        raw[1,0,0,0,1,0] = 2
        raw[1,0,0,1,1,0] = 4
        _, summaries, contrasts = summarize(raw, 12, [.2], 1)
        self.assertEqual(summaries[0]["variance"], 3)
        self.assertAlmostEqual(summaries[0]["window_mc_se"], math.sqrt(5))
        self.assertAlmostEqual(summaries[0]["model_mean_se"], 2)
        self.assertEqual(contrasts[0]["paired_diff"], -3)
