import unittest

from test_bench import analyze


class CardinalResponseTests(unittest.TestCase):
    def response(self, sos, grid_index):
        case = dict(sos=[sos], coeff_format=[32, 29], state_format=[16, 14],
                    input_codes=[], response_intervals=2)
        return analyze(case)["response"][grid_index]

    def test_dc_retains_small_residual_next_to_a_quantized_pole(self):
        row = self.response([1, -1, 1e-16, 1, -0.9999999999999, 0], 0)
        self.assertEqual(row["ideal_gain"], 0.001)
        self.assertIsNone(row["quantized_gain"])
        self.assertIsNone(row["absolute_error"])

    def test_nyquist_retains_small_residual_next_to_a_quantized_pole(self):
        row = self.response([1, 1, 1e-16, 1, 0.9999999999999, 0], 2)
        self.assertEqual(row["ideal_gain"], 0.001)
        self.assertIsNone(row["quantized_gain"])

    def test_quarter_rate_retains_difference_of_two_decimal_taps(self):
        row = self.response([0.75, 0, 0.7500000000000001, 1, 0, 0.9999999999999], 1)
        self.assertEqual(row["ideal_gain"], 0.001)
        self.assertIsNone(row["quantized_gain"])

    def test_exact_zero_numerator_on_a_resolved_denominator(self):
        for taps, index in [([0.1,-0.3,0.2],0), ([0.1,0.3,0.2],2), ([0.1,0,0.1],1)]:
            with self.subTest(taps=taps):
                self.assertEqual(self.response(taps+[1,0,0],index)["ideal_gain"], 0)

    def test_near_unresolved_denominator_keeps_null(self):
        row = self.response([1,-1,1e-16,1,-0.99999999999999,0],0)
        self.assertIsNone(row["ideal_gain"])
