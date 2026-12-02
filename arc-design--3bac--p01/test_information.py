import math
import unittest

import numpy as np

from design_information import predict, variance_factors


class DesignInformation(unittest.TestCase):
    def test_three_locus_analytic_formula(self):
        aperture, count = 60.,32
        c = math.cos(math.radians(aperture/2))
        # Endpoint means use N/2 touches across 2 sites; middle mean uses 1 site.
        ideal = (1+c*c) / ((count/2)*(1-c)**2)
        grouped = (.5+c*c) / (1-c)**2
        np.testing.assert_allclose(variance_factors("three",aperture,count), [ideal,grouped])

    def test_crossover_with_bracketing(self):
        tau = predict(60,32,.005,0)["crossover_site_sd_over_radius"]
        before, root, after = [predict(60,32,.005,tau*m) for m in (.5,1,1.5)]
        self.assertLess(before["three_relative_sd"], before["uniform_relative_sd"])
        self.assertAlmostEqual(root["three_relative_sd"], root["uniform_relative_sd"])
        self.assertGreater(after["three_relative_sd"], after["uniform_relative_sd"])

    def test_covariance_by_independent_dense_matrix(self):
        angles=np.radians(np.repeat([-30.,0.,30.],[8,16,8]))
        design=np.column_stack((np.cos(angles),np.sin(angles),np.ones(32)))
        inverse=np.linalg.solve(design.T@design,design.T)
        covariance=np.eye(32)*.005**2 + (angles[:,None] == angles)*.007**2
        oracle=np.sqrt((inverse @ covariance @ inverse.T)[2,2])
        self.assertAlmostEqual(predict(60,32,.005,.007)["three_relative_sd"],oracle, places=12)


if __name__ == "__main__":
    unittest.main()
