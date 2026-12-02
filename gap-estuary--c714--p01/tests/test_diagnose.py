import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

from diagnose import diagnose, one_fit
from estuary import projector, powers


class DiagnoseTests(unittest.TestCase):
    def test_six_identical_decimal_measurements_have_no_variance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "constant.csv"
            data.write_text("day,value\n" + "".join(f"{i},0.1\n" for i in range(6)))
            with self.assertRaisesRegex(ValueError, "variance"):
                diagnose(data, [.27, .73], root / "out")
            self.assertFalse((root / "out").exists())

    def test_large_intercept_preserves_grid_scores_and_exported_residuals(self):
        t = np.arange(8.)
        changes = np.array([0.,0.,2.,2.,0.,0.,2.,2.])
        baseline = 1e16
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"offset.csv"
            np.savetxt(path,np.column_stack((t,baseline+changes)),delimiter=",",
                       header="day,value",comments="")
            result = diagnose(path,[.25,.20],root/"out")
            with (root/"out/fits.csv").open() as stream:
                fits = list(csv.DictReader(stream))
            with (root/"out/periodogram.csv").open() as stream:
                grid = list(csv.DictReader(stream))
            for key,f in (("a",.25),("b",.20)):
                # Solve the small raw values independently, including the intercept.
                phase = 2*np.pi*f*t
                design = np.column_stack((np.ones(len(t)),np.cos(phase),np.sin(phase)))
                prediction = design @ np.linalg.lstsq(design,changes,rcond=None)[0]
                residual = changes-prediction
                rss = residual @ residual
                expected_power = 1-rss/8
                model = result["model_"+key]
                self.assertAlmostEqual(model["power"],expected_power)
                self.assertAlmostEqual(model["rss"],rss)
                _,single = one_fit(t,baseline+changes,f)
                self.assertAlmostEqual(single["power"],expected_power)
                grid_row = min(grid,key=lambda row:abs(float(row["cycles_per_day"])-f))
                self.assertAlmostEqual(float(grid_row["power"]),expected_power)
                np.testing.assert_allclose([float(row["residual_"+key]) for row in fits],
                                           residual,atol=2e-14)
                np.testing.assert_allclose([float(row["fit_"+key+"_minus_origin"]) for row in fits],
                                           prediction,atol=2e-14)
            self.assertEqual(result["value_origin"],baseline)

    def test_measured_values_choose_known_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"observations.csv"
            t = np.array([10,11.2,12.31,14.7,16.11,18.9,22.07,29.01,35.17,42])
            y = 20+2*np.sin(2*np.pi*.27*t)
            np.savetxt(path,np.column_stack((t,y)),delimiter=",",header="day,value",comments="")
            report = diagnose(path,[.27,.73],root/"out")
            self.assertEqual(report["pair_result"],"a_higher")
            self.assertAlmostEqual(report["model_a"]["rss"],0.)
            self.assertGreater(report["model_b"]["rss"],1.)
            self.assertAlmostEqual(report["grid_best_candidates"][0],.27)
            with (root/"out/fits.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            np.testing.assert_allclose([float(r["fit_a"]) for r in rows],y)

    def test_even_day_constant_harmonic_has_zero_power(self):
        t = 2*np.arange(17.)
        y = t**2
        # At 0.5 cycles/day every visit is at the exact same phase.
        fitted, model = one_fit(t,y,.5)
        self.assertEqual(model["rank_including_constant"],1)
        self.assertAlmostEqual(model["power"],0)
        self.assertAlmostEqual(powers(projector(t),y)[160],0)
        np.testing.assert_allclose(fitted,np.full(len(t),y.mean()),atol=1e-10)

    def test_off_grid_pair_tie_on_translated_lattice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"observations.csv"
            t = np.arange(33.)+.113
            y = 9+np.sin(2*np.pi*.7271*t)+.5*np.cos(2*np.pi*.11*t)
            np.savetxt(path,np.column_stack((t,y)),delimiter=",",header="day,value",comments="")
            report = diagnose(path,[.7271,.2729],root/"out")
            self.assertEqual(report["pair_result"],"numerical_tie")
            self.assertEqual(len(report["grid_best_candidates"]),2)
            self.assertAlmostEqual(sum(report["grid_best_candidates"]),1.)
