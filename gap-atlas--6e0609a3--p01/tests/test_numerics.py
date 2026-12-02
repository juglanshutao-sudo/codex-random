import csv
import tempfile
import unittest
from pathlib import Path
import numpy as np
from gap_atlas import fit, fill_csv


class NumericalBoundaryTests(unittest.TestCase):
    def test_time_and_amplitude_unit_invariance(self):
        x = np.array([0., 1., 2.])
        y = np.array([0., 1., 4.])
        for xscale in (1e-155, 1e180):
            for yscale in (1., 1e250, 1e-260):
                with self.subTest(xscale=xscale, yscale=yscale):
                    linear, cubic = fit(x*xscale, y*yscale, np.array([-.1,.5,3])*xscale)
                    self.assertAlmostEqual(linear[1]/yscale, .5)
                    self.assertAlmostEqual(cubic[1]/yscale, .3125)
                    self.assertTrue(np.isnan(cubic[[0,2]]).all())

    def test_absolute_epoch_relative_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/'src.csv', Path(tmp)/'out.csv'
            src.write_text('time,value\n1700000000000000000,0\n1700000000000000001,\n1700000000000000002,2\n')
            fill_csv(src,dst)
            with dst.open() as fp:
                center = list(csv.DictReader(fp))[1]
            self.assertEqual(center['time'],'1700000000000000001')
            self.assertEqual(float(center['linear']), 1.)
            self.assertEqual(float(center['pchip']), 1.)

    def test_unrepresentable_spacing_preserves_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/'src.csv', Path(tmp)/'out.csv'
            src.write_text('time,value\n0,1\n1,\n1.000000000000000000001,3\n2,4\n')
            dst.write_bytes(b'already present')
            with self.assertRaisesRegex(ValueError,'represent'):
                fill_csv(src,dst)
            self.assertEqual(dst.read_bytes(), b'already present')
