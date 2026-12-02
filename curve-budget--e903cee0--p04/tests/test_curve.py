import csv
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import curve_budget as cb


class CurveTests(unittest.TestCase):
    def test_every_budget_has_ordered_original_endpoints(self):
        for n in range(2, 35):
            for k in range(2, n + 1):
                for ys in ([3] * n, [i % 4 - 2 for i in range(n)]):
                    s = cb.Series(list(range(n)), ys)
                    for method in cb.METHODS:
                        with self.subTest(n=n, k=k, method=method):
                            idx = s.select(method, k)
                            self.assertEqual(len(idx), k)
                            self.assertEqual(idx, sorted(set(idx)))
                            self.assertEqual((idx[0], idx[-1]), (0, n - 1))

    def test_three_vertex_lttb_uses_time_geometry(self):
        s = cb.Series([0, 1, 2, 9, 10], [0, 2, 6, 8, 10])
        self.assertEqual(s.select('lttb', 3), [0, 2, 4])

    def test_impulse_probe(self):
        s = cb.Series(list(range(17)), [int(i == 3) for i in range(17)])
        stride = s.select('uniform', 5)
        self.assertEqual(stride, [0, 4, 8, 12, 16])
        self.assertAlmostEqual(s.scores(stride)['rmse'], 1 / math.sqrt(17))
        self.assertGreater(s.scores([0,3,8,12,16])['rmse'], s.scores(stride)['rmse'])
        self.assertEqual(s.scores([0,2,3,4,16])['rmse'], 0)

    def test_nonuniform_time_interpolation(self):
        s = cb.Series([0, 1, 10], [0, 3, 10])
        self.assertAlmostEqual(s.scores([0, 2])['rmse'], 2 / math.sqrt(3))

    def test_camera_uses_original_axes(self):
        s = cb.Series([0,1,2], [0,1,0])
        # 3 by 2 pixels. Original occupies (0,0),(1,1),(2,0).
        # Reduced occupies (0,0),(1,0),(2,0).
        self.assertEqual(s.scores([0,2], 3, 2)['pixel_loss'], .5)
        self.assertEqual(s.scores([0,1,2], 9, 5)['pixel_loss'], 0)

    def test_extrema_plateaus_and_opposite_signs(self):
        self.assertEqual(cb.Series(range(8), [0,3,3,-2,5,0,0,0]).select('extrema', 4), [0,3,4,7])
        self.assertEqual(cb.Series(range(8), [9]*8).select('extrema', 4), [0,1,6,7])

    def test_validation(self):
        for x,y in [([0],[1]), ([0,0],[0,1]), ([1,0],[2,3]), ([0,1],[0,float('nan')])]:
            with self.assertRaises(ValueError):
                cb.Series(x,y)
        for budget in (0,1,4):
            with self.assertRaises(ValueError):
                cb.Series([0,1,2], [0,1,2]).select('uniform', budget)

    def test_csv_cli(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / 'series.csv'
            source.write_text('x,y\n0,0\n1,1\n2,0\n')
            cmd = [sys.executable, 'curve_budget.py', str(source), '--budget', '2']
            result = subprocess.run(cmd, text=True, capture_output=True, check=True)
            self.assertEqual(json.loads(result.stdout)['indices'], [0,2])
            source.write_text('x,y\n0,0\n0,1\n')
            result = subprocess.run(cmd, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('increasing', result.stderr)


if __name__ == '__main__':
    unittest.main()
