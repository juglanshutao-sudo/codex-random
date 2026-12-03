"""Offline regression tests, includes a forward check from dynamical integration."""
import csv
import math
from pathlib import Path
import random
import tempfile
import unittest
from lab import G, write_csv
from paired import run_paired, thin
from pivots import two_period_gravity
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

    def test_two_clocks(self):
        h, j = .20, 5/12
        t, u = period(1,h,G),period(1,j,G)
        e = .001
        r = two_period_gravity(1,-h,j,t,u,e)
        self.assertEqual(r,two_period_gravity(1,j,-h,u,t,e))
        self.assertAlmostEqual(r["g_m_s2"],G,places=12)
        corners = [TAU**2*(j*j-h*h)/(j*(u+du)**2-h*(t+dt)**2)
                   for du in (-e,e) for dt in (-e,e)]
        for actual,expected in zip(r["interval_m_s2"],(min(corners),max(corners))):
            self.assertAlmostEqual(actual,expected,places=12)
        self.assertEqual(two_period_gravity(1,-h,h,t,u,e)["status"],"equal_radii")
        j = .2805
        r = two_period_gravity(1,-.28,j,period(1,.28,G),period(1,j,G),e)
        self.assertEqual(r["status"],"unbounded_above")
        self.assertIsNone(r["interval_m_s2"][1])
        self.assertEqual(two_period_gravity(1,-.2,.4,2,1,0)["status"],"incompatible_positive_g")

    def test_paired_observations(self):
        dense = make_grid(1,.005,G,10,.010,random.Random(4117))
        sparse = thin(dense)
        self.assertEqual(len(sparse),50)
        for x,n,t in sparse:
            self.assertAlmostEqual(x/.020,round(x/.020))
            self.assertIn((x,n,t),dense)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            summary = run_paired(out,G,4141,12,10)
            with (out/"paired-trials.csv").open() as stream:
                records = list(csv.DictReader(stream))
            self.assertEqual(len(records),48)
            for group in summary["conditions"]:
                rows = [r for r in records if int(r["step_mm"]) == group["step_mm"] and
                        float(r["offset_m"]) == group["offset_m"]]
                self.assertEqual(len(rows),12)
                self.assertEqual(sum(r["status"]=="ambiguous" for r in rows),group["ambiguous"])
                self.assertEqual(sum(int(r["n_pairs"])==0 for r in rows),group["no_usable_pair"])
                errors = []
                for r in rows:
                    gs = [float(r[key]) for key in ("g_left_inner","g_left_outer") if r[key]]
                    if gs:
                        errors.append(sum(abs(g/G-1)*100 for g in gs)/len(gs))
                if errors:
                    self.assertAlmostEqual(group["conditional_mean_abs_rel_error_pct"],sum(errors)/len(errors))
            quiet = run_paired(out,G,4150,1,0)
            self.assertTrue(all(row["complete_two"]==1 for row in quiet["conditions"]))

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
