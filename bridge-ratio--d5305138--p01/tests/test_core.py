import unittest
from bridge_ratio.model import Case, analyze

class BridgeTest(unittest.TestCase):
    def test_shared_offset_cancels_denominator(self):
        c = Case.parse(dict(rref=1000, vin=1, vout=.5, errors={"shared":{"halfwidth":.1,"distribution":"uniform"}}))
        a = analyze(c)
        self.assertEqual(a["gap_support_V"], [.5,.5])
        self.assertAlmostEqual(a["gum_u_ohm"], 200/(3**.5))

    def test_boundary_moment_orders(self):
        for law2,law3,mean,var in [("uniform",None,False,False),("triangular",None,True,False),
                                   ("uniform","uniform",True,False),("uniform","triangular",True,True)]:
            errors={"vin":{"halfwidth":.25 if law3 else .5,"distribution":law2}}
            if law3:
                errors["vout"]={"halfwidth":.25,"distribution":law3}
            a=analyze(Case.parse(dict(rref=1,vin=1.5,vout=1,errors=errors)))
            self.assertEqual((a["domain"],a["mean_exists"],a["variance_exists"]),("touch",mean,var))

    def test_covariance_and_empirical_moments(self):
        import numpy as np
        from bridge_ratio.model import draw
        c=Case.parse(dict(rref=2,vin=5,vout=3,errors={"shared":{"halfwidth":.3,"distribution":"triangular"},
                         "vin":{"halfwidth":.2},"vout":{"halfwidth":.1}}))
        expected=np.array([[0,0,0],[0,.015+.04/3,.015],[0,.015,.015+.01/3]])
        np.testing.assert_allclose(analyze(c)["covariance"],expected)
        _,raw=draw(c,np.random.default_rng(613),200000)
        np.testing.assert_allclose(np.cov(raw.T),expected,atol=.0003)

    def test_crossing_probability_and_reference(self):
        from bridge_ratio.propagate import simulate, independent_check
        c=Case.parse(dict(rref=1,vin=1.5,vout=1,errors={"vin":{"halfwidth":1}}))
        a,x=simulate(c,41,[32768],.01)
        self.assertEqual(a["domain"],"crossing")
        self.assertFalse(a["mean_exists"])
        self.assertAlmostEqual(a["invalid_probability"],.25,delta=.01)
        # Valid gap conditional on positivity is Uniform(0,1.5).
        from numpy.testing import assert_allclose
        exact=[1/(1.5*.975),1/(1.5*.025)]
        for value,(lo,hi) in zip(exact,a["history"][-1]["bands"]):
            self.assertLessEqual(lo,value)
            self.assertGreaterEqual(hi,value)
        r=independent_check(c,23,120000,a["intervals_ohm"],.01,False)
        assert_allclose(r["quantiles_ohm"],exact,rtol=.04)
        self.assertIsNone(r["sd_ohm"])

    def test_invalid_case(self):
        for errors in [{"other":{}},{"vin":{"distribution":"bogus"}},{"rref":{"halfwidth":1}}]:
            with self.assertRaises(ValueError):
                Case.parse(dict(rref=1,vin=1,vout=.5,errors=errors))

    def test_quadrature_closed_form(self):
        import math
        from bridge_ratio.moments import check
        c=Case.parse(dict(rref=1,vin=2,vout=1,errors={"vin":{"halfwidth":.5}}))
        # 1/D, D uniformly distributed on [0.5,1.5].
        r=check(c,16)
        self.assertAlmostEqual(r["mean_ohm"],math.log(3),places=12)
        self.assertAlmostEqual(r["sd_ohm"],math.sqrt(4/3-math.log(3)**2),places=12)
