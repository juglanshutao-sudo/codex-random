"""Independent geometric and residual checks on the reported measurement diagnostics."""
from math import asin, degrees, exp, sqrt
import unittest

import numpy as np

from polarimetry import Design, axial_error, trial_metrics


class DiagnosticTests(unittest.TestCase):
    def test_ideal_and_40sigma_readings(self):
        design = Design.make([0,45,90,135], 1)
        perfect = design.fit([40,25,10,25])
        broken = design.fit([60,5,30,5])
        np.testing.assert_allclose(perfect["stokes"], broken["stokes"], atol=1e-13)
        self.assertEqual(perfect["axis_status"], broken["axis_status"])
        self.assertEqual(perfect["model_fit"]["status"], "compatible")
        self.assertEqual(broken["model_fit"]["status"], "lack_of_fit")
        self.assertEqual(broken["model_fit"]["residual_df"], 1)
        self.assertAlmostEqual(broken["model_fit"]["chi_square"], 1600)
        self.assertAlmostEqual(perfect["model_fit"]["chi_square"], 0)

    def test_isotropic_arc_and_global_rotation(self):
        for rotation in (0,13,92,179):
            design = Design.make(np.array([0,45,90,135])+rotation, 1)
            ellipse = design.fit([40,25,10,25])["polarization_ellipse"]
            arc = ellipse["axis_interval"]
            # Circular Q,U uncertainty: tangent makes asin(radius/amplitude)
            # with the center. Halving both ray angles gives this total axial width.
            width = degrees(asin(sqrt(-2*np.log(.05)*2)/30))
            self.assertAlmostEqual(arc["width_deg"], width)
            self.assertAlmostEqual(axial_error(arc["start_deg"], rotation), -width/2)
            self.assertAlmostEqual(axial_error(arc["end_deg"], rotation), width/2)
            self.assertEqual(arc["wraps_zero"], rotation in (0,179))

    def test_significant_narrow_ellipse_with_broad_angle(self):
        design = Design.make([0,5,10,15], 1)
        eig, vec = np.linalg.eigh(np.linalg.inv(design.matrix.T @ design.matrix)[1:,1:])
        qu = 4*np.sqrt(eig[0])*vec[:,0]
        fit = design.fit(design.matrix @ [100,*qu])
        ellipse = fit["polarization_ellipse"]
        self.assertEqual(fit["axis_status"], "low_signal")
        self.assertEqual(ellipse["zero_test"], "zero_excluded")
        self.assertAlmostEqual(ellipse["mahalanobis_sq"], 16)
        # Sample the ellipse boundary independently from the tangent equations.
        phase = np.linspace(0, 2*np.pi, 20001)
        boundary = qu[:,None] + vec @ (np.sqrt(-2*np.log(.05)*eig)[:,None] *
                                      np.array([np.cos(phase),np.sin(phase)]))
        center = np.rad2deg(np.arctan2(qu[1], qu[0]))/2
        delta = axial_error(np.rad2deg(np.arctan2(boundary[1],boundary[0]))/2, center)
        arc = ellipse["axis_interval"]
        self.assertAlmostEqual(arc["width_deg"], np.ptp(delta), places=5)
        self.assertGreater(arc["width_deg"], 80)
        self.assertAlmostEqual(axial_error(arc["start_deg"], center), delta.min(), places=5)
        self.assertAlmostEqual(axial_error(arc["end_deg"], center), delta.max(), places=5)

    def test_null_deterministic_and_rank_deficient(self):
        for sigma in (0,1):
            design = Design.make([0,45,90,135], sigma)
            zero = design.fit([2]*4)["polarization_ellipse"]
            self.assertEqual(zero["axis_interval"]["width_deg"], 180)
            self.assertIsNone(zero["axis_interval"]["start_deg"])
        exact = Design.make([0,45,90,135], 0)
        self.assertEqual(exact.fit([40,25,10,25])["polarization_ellipse"]["axis_interval"]["width_deg"], 0)
        impossible = exact.fit([60,5,30,5])
        self.assertEqual(impossible["model_fit"]["status"], "exact_inconsistent")
        self.assertIsNone(impossible["model_fit"]["p_value"])
        self.assertIsNone(impossible["polarization_ellipse"]["axis_interval"])
        rank2 = Design.make([0,90,0,90], 1).fit([7,0,3,0])
        self.assertIsNone(rank2["polarization_ellipse"])
        self.assertEqual(rank2["model_fit"]["residual_df"], 2)
        self.assertAlmostEqual(rank2["model_fit"]["p_value"], exp(-4))

    def test_zero_study_records_false_positive_rates(self):
        truth = np.array([100.,0.,0.])
        noise = np.random.default_rng(813).normal(0,2,(12000,4))
        for angles in ([12,57,102,147],[12,17,22,27]):
            design = Design.make(angles, 2)
            values = design.matrix @ truth + noise
            stats, _ = trial_metrics(design, values, truth, 179)
            self.assertIsNone(stats["axis_mae_resolved_deg"])
            self.assertLess(abs(stats["ellipse_nonzero_fraction"]-.05), .01)
            self.assertLessEqual(stats["axis_resolved_count"], stats["ellipse_nonzero_count"])
            q = np.linalg.lstsq(design.matrix, values.T, rcond=None)[0][1:]
            cov = 4 * np.linalg.inv(design.matrix.T @ design.matrix)[1:,1:]
            q2 = np.sum(q*np.linalg.solve(cov,q),axis=0)
            self.assertEqual(stats["ellipse_nonzero_count"], np.sum(q2 > -2*np.log(.05)))
