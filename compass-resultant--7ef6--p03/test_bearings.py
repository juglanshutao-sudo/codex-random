import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from bearings import error_deg, estimate

ROOT = Path(__file__).resolve().parent


class CompassTests(unittest.TestCase):
    def test_seam(self):
        r = estimate([359, 1], 'deg', target=0)
        self.assertEqual(r['arithmetic_error_deg'], 180)
        self.assertAlmostEqual(r['reported_error_deg'], 0)
        self.assertAlmostEqual(r['R'], math.cos(math.radians(1)))

    def test_rotation_duplication_period_and_units(self):
        vals = [348, -3, 4, 721]
        base = estimate(vals, 'deg', target=0)
        for offset in (7, 97, 180, 270, 500):
            transformed = estimate([math.radians(v + offset) for v in vals] * 3, 'rad', target=math.radians(offset))
            self.assertAlmostEqual(transformed['R'], base['R'])
            self.assertAlmostEqual(transformed['reported_error_deg'], base['reported_error_deg'])
            self.assertLess(error_deg(transformed['circular_deg'], base['circular_deg'] + offset), 1e-10)

    def test_mixture_and_cutoff(self):
        for zeroes in range(9):
            vals = [0] * zeroes + [180] * (8 - zeroes)
            r = estimate(vals, 'deg')
            self.assertAlmostEqual(r['R'], abs(2 * zeroes / 8 - 1))
            self.assertAlmostEqual(r['circular_variance'], 1 - r['R'])
            if zeroes == 4:
                self.assertIsNone(estimate(vals, 'deg', 0)['circular_deg'])
            else:
                self.assertLess(error_deg(r['reported_deg'], 0 if zeroes > 4 else 180), 1e-10)
        self.assertIsNone(estimate([0, 179.9], 'deg')['reported_deg'])
        self.assertAlmostEqual(estimate([47.3] * 5, 'deg', 1)['reported_deg'], 47.3)
        self.assertEqual(estimate([90], 'deg', 1)['reported_deg'], 90)

    def test_invalid_input(self):
        for angles, unit, cutoff in [([], 'deg', .25), ([True], 'deg', .25), ([math.nan], 'deg', .25),
                                     ([1], [], .25), ([1], 'deg', -.1), ([1], 'deg', 1.1), ([1], 'deg', math.inf)]:
            with self.subTest(angles=angles, unit=unit, cutoff=cutoff), self.assertRaises(ValueError):
                estimate(angles, unit, cutoff)

    def test_cli(self):
        cmd = [sys.executable, str(ROOT / 'compass.py'), 'estimate', '-']
        for name in ('opposing', 'seam'):
            p = subprocess.run(cmd, input=(ROOT / f'examples/{name}.json').read_text(), capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(p.stdout)['decision'], 'reported' if name == 'seam' else 'below_cutoff')
        for text in ['bad JSON', '{}', '[]', '{"unit":"deg","angles":[0],"typo":0}']:
            p = subprocess.run(cmd, input=text, capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertTrue(p.stderr.startswith('compass: '))


if __name__ == '__main__':
    unittest.main()
