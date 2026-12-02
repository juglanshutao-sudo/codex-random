import math
import unittest
from test_lumen_rake import profile
from lumen_rake import ledger


class CoverageAndCones(unittest.TestCase):
    def test_explicit_closure_and_pole_spread(self):
        raw = profile(h=(0,90,183), rows=((10,10),(20,20),(40,40)), edition="IES:LM-63-2019")
        with self.assertRaisesRegex(ValueError,'177'):
            ledger(raw, 'modern', [0,180])
        result = ledger(raw, 'modern', [0,180], assume_periodic=True)
        self.assertEqual(result['horizontal_coverage']['inferred_seam_deg'],177)
        self.assertEqual(result['pole_readings_cd']['0'],{'min':10,'max':40})
        self.assertTrue(any('pole' in w.lower() for w in result['warnings']))

    def test_uniform_cone_angle(self):
        result=ledger(profile(), 'constant', [0,180], percentiles=[10,50,90])
        for item in result['flux_cones']:
            expected = math.degrees(math.acos(1-2*item['percent']/100))
            self.assertAlmostEqual(item['half_angle_deg'], expected, places=10)
        self.assertFalse(any('pole' in w.lower() for w in result['warnings']))
