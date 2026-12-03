import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from test_desk import CUBE, REAL, FIXED, cli, result
from sensitivity import vary_pair


class TestSensitivity(unittest.TestCase):
    def test_published_and_typo(self):
        r = result(REAL)
        v = vary_pair(r,['a','b'])
        self.assertEqual(v['rho_interval'],[-1.,1.])
        self.assertTrue(v['declared_within'])
        self.assertAlmostEqual(v['variance_intercept_A6'] +
                               v['required_rho']*v['variance_slope_A6'], .1**2)
        self.assertFalse(vary_pair(result(REAL.replace('1267.74(10)','1297.74(1000)')),
                                   ['a','b'])['declared_within'])

    def test_three_coupled_axes(self):
        m = json.loads((ROOT/'examples/coupled.json').read_text())
        r = result(CUBE.replace('1000(6)','1000(5)'),m)
        v = vary_pair(r,['a','b'])
        self.assertEqual(v['rho_interval'],[.28,1])
        self.assertEqual(v['su_interval_A3'],[5.2,math.sqrt(32.8)])
        self.assertEqual(v['required_rho'],.025)
        self.assertFalse(v['declared_within'])
        self.assertTrue(v['rounding']['baseline_matches'])
        self.assertEqual(v['rounding']['rho_interval'],[.28,.68125])
        finer = vary_pair(result(CUBE.replace('1000(6)','1000.0(50)'),m),['a','b'])
        self.assertFalse(finer['rounding']['baseline_matches'])
        self.assertIsNone(finer['rounding']['rho_interval'])

    def test_singular_and_negative_slope(self):
        # With a=c and b uncorrelated to c, rho(a,b) must equal zero.
        m = dict(FIXED,correlations=[['a','c',1]])
        v = vary_pair(result(CUBE,m),['a','b'])
        self.assertEqual(v['rho_interval'],[0.,0.])
        s = result(CUBE.replace('_cell_angle_gamma    90','_cell_angle_gamma    100(1)'),
                   dict(source='test',fixed=['alpha','beta']))
        v = vary_pair(s,['a','gamma'])
        self.assertLess(v['variance_slope_A6'],0)
        self.assertLess(*v['su_interval_A3'])

    def test_singular_background(self):
        # A perfectly dependent pair within the block being eliminated.
        m=dict(source="test",correlations=[['alpha','gamma',1],['a','alpha',.4],
                                           ['a','gamma',.4],['b','alpha',.5],
                                           ['b','gamma',.5],['a','b',.2]])
        v = vary_pair(result(REAL,m),['a','b'])
        self.assertAlmostEqual(v['rho_interval'][0],.2-math.sqrt(.84*.75))
        self.assertAlmostEqual(v['rho_interval'][1],.2+math.sqrt(.84*.75))

    def test_zero_missing_and_groups(self):
        v=vary_pair(result(CUBE),['a','b'])
        self.assertEqual(v['status'],'unknown')
        self.assertIsNone(v['su_interval_A3'])
        v=vary_pair(result(CUBE.replace('10.00(2)','10.00(0)'),FIXED),['a','b'])
        self.assertIsNone(v['required_rho'])
        self.assertEqual(v['su_interval_A3'],[0,0])
        v=vary_pair(result(CUBE.replace('1000(6)','1000'),FIXED),['b','a'])
        self.assertIsNone(v['declared_within'])
        m=dict(FIXED,equal=[['a','b']])
        self.assertEqual(vary_pair(result(CUBE,m),['a','c'])['su_interval_A3'],[2.,6.])
        with self.assertRaises(ValueError):
            vary_pair(result(CUBE,m),['b','c'])

    def test_cli(self):
        p=ROOT/'examples/compound_2.cif'
        cmd=cli('review',p,'--vary','a','b','--json')
        self.assertEqual(cmd.returncode,0)
        self.assertTrue(json.loads(cmd.stdout)['blocks'][0]['pair_sensitivity']['declared_within'])
        self.assertEqual(cli('review',p,'--vary','a','a').returncode,2)
        self.assertEqual(cli('review',p,'--vary','a','typo').returncode,2)
