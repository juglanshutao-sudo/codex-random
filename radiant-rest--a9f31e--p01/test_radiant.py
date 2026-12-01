import csv
import math
from pathlib import Path
import tempfile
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

    def test_verified_grid_and_tampered_cell(self):
        from verify_grid import verify
        evidence = Path(__file__).parent / "evidence"
        self.assertEqual(verify(evidence)["within_5pct_recounted"], {"ambient": 1857, "initial": 1649})
        with (evidence / "errors.csv").open() as src:
            first = next(csv.DictReader(src))
        first["error_pct_initial"] = "0"
        with tempfile.TemporaryDirectory() as directory:
            with (Path(directory)/"errors.csv").open("w", newline="") as dst:
                writer = csv.DictWriter(dst, fieldnames=first.keys())
                writer.writeheader()
                writer.writerow(first)
            with self.assertRaisesRegex(ValueError, "inconsistent signed error"):
                verify(directory)

    def test_midpoint_and_counterexample(self):
        t = CASE.solve(include_midpoint=True)
        center_K = 300 + math.sqrt((600-300)*(450-300))
        h = .8 * SIGMA * (center_K+300) * (center_K**2+300**2)
        expected = 900/(.12*h) * math.log(2)
        self.assertAlmostEqual(t["time_s"]["log_midpoint"], expected, places=10)
        hot = replace(CASE, initial_K=1200, target_K=300.9)
        self.assertGreater(hot.solve(include_midpoint=True)["error_pct"]["log_midpoint"], 22)

    def test_invalid(self):
        for kw in ({"emissivity": 0}, {"emissivity": 2}, {"ambient_K": -3}, {"target_K": 300},
                   {"initial_K": math.nan}, {"capacity_J_K": math.inf}, {"target_K": 601}):
            with self.assertRaises(ValueError):
                replace(CASE, **kw).solve()


if __name__ == "__main__":
    unittest.main()
