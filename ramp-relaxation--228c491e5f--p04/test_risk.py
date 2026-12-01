import unittest
from risk import risk_terms, ratio, threshold_noise, threshold_delay


class ExactRisk(unittest.TestCase):
    def test_perfect_timing_and_no_noise(self):
        terms = risk_terms(.25, 1.2, 1.2)
        self.assertEqual(ratio(terms, 0), 0)
        # Both estimators see identical noise but ramp amplitudes divide by attenuation.
        self.assertGreater(terms[1][1], terms[0][1])

    def test_independent_reviewers_values(self):
        terms = risk_terms(.25, 1.2, 1.26)
        self.assertAlmostEqual(ratio(terms, 300), .317964, places=5)
        self.assertAlmostEqual(ratio(terms, 2000), 1.78234, places=5)
        self.assertAlmostEqual(ratio(risk_terms(1, 1.2, 1.26), 300), 3.002248, places=5)

    def test_thresholds_hit_target_on_each_cell(self):
        for duration in [.12, 1.2]:
            for scale in [.95, 1.05]:
                reported = duration * scale
                terms = risk_terms(.25, duration, reported)
                for target in [.8, 1.]:
                    noise = threshold_noise(terms, target)
                    delay = threshold_delay(duration, reported, target)
                    self.assertGreater(noise, 300)
                    self.assertAlmostEqual(ratio(terms, noise), target, places=11)
                    self.assertAlmostEqual(ratio(risk_terms(delay, duration, reported), 300),
                                           target, places=11)
