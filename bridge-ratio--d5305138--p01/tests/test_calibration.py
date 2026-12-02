import unittest
from bridge_ratio.calibration import evaluate

class CalibrationTest(unittest.TestCase):
    def test_pure_gain(self):
        r,x=evaluate(dict(rref=1000,vin=1,vout=.9,calibration={"gain_halfwidth":.19}))
        self.assertEqual(x.min(),x.max())
        self.assertAlmostEqual(x[0],9000,places=9)
        self.assertEqual(r["gum_variance"],0)
        self.assertEqual(r["reference"]["mc"]["mass"],1)

    def test_support_validation(self):
        for params in [{"gain_halfwidth":1},{"rho":1.1},{"offset_scale_V":2}]:
            with self.assertRaises(ValueError):
                evaluate(dict(rref=1,vin=1,vout=.5,calibration=params))
        with self.assertRaisesRegex(ValueError,"denominator"):
            evaluate(dict(rref=1,vin=1,vout=.99,errors={"vin":{"halfwidth":.012}}))

    def test_covariance_from_physical_sources(self):
        from bridge_ratio.calibration import budget
        from bridge_ratio.model import Case
        import numpy as np
        c=Case.parse(dict(rref=2,vin=3,vout=1))
        # G=.1 X, B=−.04 X+.03 Y; Vout=.06 X+.03 Y, Vin=.26 X+.03 Y.
        r=budget(c,.1,-.04,.03)
        self.assertAlmostEqual(r['covariance'][1][2],(.26*.06+.03**2)/3)
        self.assertAlmostEqual(r['gum_variance'],(.04**2+.03**2)/3)
        self.assertAlmostEqual(r['gum_variance'],r['physical_projection_variance'])
