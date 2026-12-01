import math
import unittest
from dataclasses import replace

from scipy.integrate import solve_ivp
from radiant import Body, SIGMA, dimensionless

CASE = Body(300, 600, 450, 900, 0.12, 0.8)


class RadiantTests(unittest.TestCase):
    def test_dimensional_ode_event(self):
        def stop(_, y):
            return y[0] - CASE.target_K
        stop.terminal = True
        scale = CASE.emissivity * SIGMA * CASE.area_m2 / CASE.capacity_J_K
        sol = solve_ivp(lambda _, y: -scale*(y**4 - CASE.ambient_K**4),
                        [0, 1e5], [CASE.initial_K], rtol=1e-11, atol=1e-12, events=stop)
        self.assertAlmostEqual(CASE.solve()["time_s"]["nonlinear"] / sol.t_events[0][0], 1, places=8)

    def test_endpoint_ordering(self):
        for d in (1e-6, 0.01, 0.4, 3, 9):
            for f in (0.99, 0.2, 1e-10):
                t = dimensionless(d, -math.log(f))
                self.assertLess(t["initial"], t["nonlinear"])
                self.assertLess(t["nonlinear"], t["ambient"])

    def test_scale_and_equilibrium(self):
        base = CASE.solve()["time_s"]["nonlinear"]
        self.assertAlmostEqual(replace(CASE, area_m2=0.24).solve()["time_s"]["nonlinear"], base/2)
        hotter = replace(CASE, ambient_K=600, initial_K=1200, target_K=900)
        self.assertAlmostEqual(hotter.solve()["time_s"]["nonlinear"], base/8)
        near = replace(CASE, target_K=math.nextafter(CASE.ambient_K, CASE.initial_K))
        self.assertGreater(near.solve()["time_s"]["nonlinear"], base)

    def test_invalid(self):
        for kw in ({"emissivity": 0}, {"emissivity": 2}, {"ambient_K": -3}, {"target_K": 300},
                   {"initial_K": math.nan}, {"capacity_J_K": math.inf}, {"target_K": 601}):
            with self.assertRaises(ValueError):
                replace(CASE, **kw).solve()


if __name__ == "__main__":
    unittest.main()
