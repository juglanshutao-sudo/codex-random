import csv
from datetime import date
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

import emulsion as e


class SolarTests(unittest.TestCase):
    def test_equinox(self):
        az, alt = e.sun(date(2025, 3, 21), np.array([367., 727., 1087.]), 45., 0.)
        np.testing.assert_allclose(az, [90, 180, 270], atol=2)
        self.assertAlmostEqual(alt[1], 45., delta=1)
        self.assertLess(abs(alt[0] - alt[2]), 1)

    def test_polar(self):
        times = np.arange(1440)
        for lat, summer, winter in [(80, 6, 12), (-80, 12, 6), (90, 6, 12)]:
            self.assertTrue((e.sun(date(2025, summer, 21), times, lat, 180)[1] > 0).all())
            self.assertTrue((e.sun(date(2025, winter, 21), times, lat, -180)[1] < 0).all())

    def test_camera_wrap(self):
        x, _, visible = e.project(np.array([359., 1., 180.]), np.array([2., 2., 2.]), 0, 30, 100, 80)
        self.assertTrue(visible.tolist() == [True, True, False])
        self.assertTrue(x[0] < 50 < x[1])

    def test_seasons(self):
        self.assertEqual(e.season_dates('spring', 2024, -30), (date(2024,9,1),91))
        self.assertEqual(e.season_dates('winter', 2023, 50), (date(2023,12,1),91))


class PlateTests(unittest.TestCase):
    def run_plate(self, output, *args, check=True):
        return subprocess.run([sys.executable, str(Path(e.__file__)), '--output', str(output),
                               '--width', '320', *args], capture_output=True, text=True, check=check)

    def test_print_and_energy(self):
        with tempfile.TemporaryDirectory() as td:
            for name, seed in [('a', 73), ('b', 73), ('c', 19)]:
                self.run_plate(Path(td)/name, '--start','2024-03-17','--days','4','--seed',str(seed))
            a, b, c = [Path(td)/name for name in 'abc']
            for f in ['positive.png', 'negative.png', 'daily.csv','exposure.npz']:
                self.assertEqual((a/f).read_bytes(), (b/f).read_bytes())
            self.assertNotEqual((a/'daily.csv').read_bytes(),(c/'daily.csv').read_bytes())
            with Image.open(a/'positive.png') as pos, Image.open(a/'negative.png') as neg:
                np.testing.assert_array_equal(np.asarray(pos), 255 - np.asarray(neg))
            with (a/'daily.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),4)
            observed = np.load(a/'exposure.npz')['minutes'].sum(dtype=np.float64)
            self.assertAlmostEqual(observed, sum(float(r['effective_min']) for r in rows), places=3)
            for r in rows:
                counts = [float(r[k]) for k in ('effective_min','unblocked_min','camera_min','daylight_min')]
                self.assertEqual(counts,sorted(counts))

    def test_midwinter_and_bounds(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'polar'
            self.run_plate(p,'--lat','80','--start','2024-12-21','--days','1')
            self.assertEqual(np.load(p/'exposure.npz')['minutes'].sum(),0)
            for args in [('--lat','nan'),('--lon','181'),('--days','0'),('--fov','361'),('--seed','-1')]:
                self.assertNotEqual(self.run_plate(Path(td)/'bad',*args,check=False).returncode,0)

if __name__ == '__main__':
    unittest.main()
