"""Offline regression tests, includes a forward check from dynamical integration."""
import math
from pathlib import Path
import random
import tempfile
import unittest
from lab import G, write_csv
from pivots import TAU, analyze, crossings, inversion, make_grid, model_pair, period, radial_scale, read_measurements


def dynamic_period(h):
    # Per unit mass. Integrate angle/angular velocity from rest; two successive
    # downward zero crossings measure a complete period.
    inertia = 1/12+h*h
    w2 = G*h/inertia
    dt = .001
    angle, speed, t = .005, 0, 0
    falling = []
    for _ in range(8000):
        a1, v1 = speed, -w2*angle
        a2, v2 = speed+dt*v1/2, -w2*(angle+dt*a1/2)
        a3, v3 = speed+dt*v2/2, -w2*(angle+dt*a2/2)
        a4, v4 = speed+dt*v3, -w2*(angle+dt*a3)
        new_angle = angle+dt*(a1+2*a2+2*a3+a4)/6
        speed += dt*(v1+2*v2+2*v3+v4)/6
        if angle > 0 >= new_angle:
            falling.append(t+dt*angle/(angle-new_angle))
            if len(falling)==2:
                return falling[1]-falling[0]
        angle, t = new_angle, t+dt
    raise AssertionError("missing crossings")


class RodTests(unittest.TestCase):
    def test_branches(self):
        k = radial_scale(1)
        for h,label,n in ((k,"double",1),(.2,"two_on_rod",2),(.1,"outer_off_rod",2),(1/6,"two_on_rod",2)):
            state, roots = inversion(1,period(1,h,G),G)
            self.assertEqual((state,len(roots)),(label,n))
            self.assertAlmostEqual(roots[0],min(h,k*k/h))
        self.assertEqual(inversion(1,1,G),("no_real_root",[]))

    def test_pairs(self):
        self.assertEqual(model_pair(1,-.2,.2),"mirror")
        self.assertEqual(model_pair(1,-.2,5/12),"conjugate")
        self.assertEqual(model_pair(1,.2,5/12),"same_side")
        self.assertEqual(model_pair(1,-.3,.2),"unequal_periods")
        self.assertEqual(model_pair(1,-radial_scale(1),radial_scale(1)),"double")
        self.assertAlmostEqual(.4*(TAU/period(1,.2,G))**2/G,24/37)

    def test_dynamics(self):
        for h in (.1,.2,radial_scale(1),5/12,.5):
            self.assertAlmostEqual(dynamic_period(h),period(1,h,G),places=8)

    def test_intersections_and_fit(self):
        data = [(x,t/n) for x,n,t in make_grid(1,.005,G,10,0,random.Random(1))]
        r = analyze(data,1,period(1,.2,G))
        self.assertEqual(r["status"],"two_pairs")
        self.assertAlmostEqual(r["fit_g_m_s2"],G,places=11)
        for pair in r["pairs"]:
            self.assertLess(abs(pair["g_m_s2"]/G-1),.0002)
        self.assertEqual(crossings([(-.2,1),(.3,3)],2),([],[]))
        self.assertTrue(crossings([(.1,2),(.2,2)],2)[1])
        self.assertEqual(analyze([(-.2,1),(.2,1)],1,1)["fit_g_m_s2"],None)

    def test_tangent_observation(self):
        target = 1.5245413805321204
        data = read_measurements(Path(__file__).parent/"evidence/cases/tangent.csv",1)
        result = analyze(data,1,target)
        self.assertEqual(result["status"],"one_pair")
        self.assertEqual(result["pairs"][0]["kind"],"tangent")
        self.assertAlmostEqual(result["pairs"][0]["g_m_s2"],G,places=12)
        self.assertIsNone(result["fit_g_m_s2"])
        for other in ([(.1,target)], [(data[0][0]+.0001,target),(-data[0][0]-.0001,target)]):
            self.assertFalse(analyze(other+[data[0]],1,target)["pairs"])

    def test_local_flat(self):
        data = read_measurements(Path(__file__).parent/"evidence/cases/flat.csv",1)
        result = analyze(data,1,1.6)
        self.assertEqual(result["status"],"ambiguous")
        self.assertEqual(len(result["pairs"]),1)
        self.assertAlmostEqual(result["pairs"][0]["distance_m"],.53)
        self.assertAlmostEqual(result["pairs"][0]["g_m_s2"],8.17326614465,places=9)
        both = [(x,1.6 if x in (-.3,-.2) else t) for x,t in data]
        self.assertEqual(analyze(both,1,1.6)["pairs"],[])

    def test_invalid(self):
        for x in (0,float("nan"),float("inf"),.51):
            with self.assertRaises(ValueError):
                period(1,x,G)
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder)/"bad.csv"
            for row in (("nan",10,1),(.1,0,1),(.1,10,-1),(.1,"a",1),(0,10,1),(.51,10,1)):
                write_csv(f,("x_m","cycles","elapsed_s"),[(-.2,10,1),row])
                with self.assertRaises(ValueError):
                    read_measurements(f,1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
