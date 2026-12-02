import unittest

from solver import exact_shock, step


class JumpTests(unittest.TestCase):
    def test_stationary_face_after_short_step(self):
        initial = [0.25, 0.25, 0.75, 0.75]
        for name, delta in [('godunov', 0), ('classical_lf', 0.25),
                            ('fixed_rusanov', 0.25 * 0.0005)]:
            with self.subTest(scheme=name):
                actual, left_flux, right_flux = step(initial, 0.25, 0.75, 0.0005, name)
                for got, expected in zip(actual, [0.25, 0.25 + delta, 0.75 - delta, 0.75]):
                    self.assertAlmostEqual(got, expected, places=14)
                self.assertAlmostEqual(left_flux, right_flux)

    def test_exact_moving_shock_cell_average(self):
        # Speed 0.25, t=1, h=0.5. The front bisects cell [0,0.5].
        self.assertEqual(exact_shock(4, 0.25, 0.5, 1.0), [0.25, 0.25, 0.375, 0.5])


if __name__ == '__main__':
    unittest.main()
