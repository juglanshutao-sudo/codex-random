import math
import unittest

from geneva import Geneva, series


class Geometry(unittest.TestCase):
    def test_four_slot_checkpoints(self):
        model = Geneva(4, 80, 60)
        for time, event, angle in [(0, 'entry', 0), (.125, 'drive', -45),
                                    (.25, 'exit', -90), (.8, 'dwell', -90),
                                    (1, 'entry', -90), (1.25, 'exit', -180)]:
            p = model.at(time)
            self.assertEqual(p['state'], event)
            self.assertAlmostEqual(math.degrees(p['wheel_rad']), angle)
        self.assertAlmostEqual(model.at(.125)['omega_rad_s'], -math.tau*(1+math.sqrt(2)))

    def test_edges_are_one_sided(self):
        m = Geneva(4, 80, 60)
        for t, left, right in [(0, 0, -math.tau**2), (.25, math.tau**2, 0)]:
            p = m.at(t)
            self.assertIsNone(p['alpha_rad_s2'])
            self.assertEqual(p['omega_rad_s'], 0)
            self.assertAlmostEqual(p['alpha_left_rad_s2'], left)
            self.assertAlmostEqual(p['alpha_right_rad_s2'], right)
            h = 1e-7
            self.assertAlmostEqual(-m.at(t-h)['omega_rad_s']/h, left, delta=.001)
            self.assertAlmostEqual(m.at(t+h)['omega_rad_s']/h, right, delta=.001)

    def test_slot_order_and_derivatives(self):
        for n in (3, 4, 5, 8, 36, 1000):
            m = Geneva(n, 100, 20)
            for k in (-4, -1, 0, 1, 2, n):
                for fraction in (.12, .37, .64, .89):
                    t = (k + fraction*m.moving_fraction)*m.period
                    p = m.at(t)
                    q = m.at(t+m.period)
                    self.assertEqual(p['slot'], k % n)
                    self.assertAlmostEqual(q['wheel_rad']-p['wheel_rad'], -math.tau/n)
                    psi = math.pi+math.pi/n + p['slot']*math.tau/n + p['wheel_rad']
                    dx, dy = p['pin_x_mm']-100, p['pin_y_mm']
                    self.assertAlmostEqual(dx*math.sin(psi)-dy*math.cos(psi), 0, places=9)
                    rho = dx*math.cos(psi)+dy*math.sin(psi)
                    self.assertGreaterEqual(rho, m.center-m.radius-1e-9)
                    self.assertLessEqual(rho, m.center*math.cos(math.pi/n)+1e-9)
                    h = 1e-6*m.period
                    lo, hi = m.at(t-h), m.at(t+h)
                    self.assertAlmostEqual((hi['wheel_rad']-lo['wheel_rad'])/(2*h),
                                           p['omega_rad_s'], delta=1e-7)
                    self.assertAlmostEqual((hi['omega_rad_s']-lo['omega_rad_s'])/(2*h),
                                           p['alpha_rad_s2'], delta=1e-6)

    def test_units_and_event_sampling(self):
        a, b = Geneva(6, 20, 30), Geneva(6, 40, 60)
        p, q = a.at(.1), b.at(.05)
        for col, scale in [('wheel_rad', 1), ('omega_rad_s', 2),
                           ('alpha_rad_s2', 4), ('pin_x_mm', 2), ('pin_y_mm', 2)]:
            self.assertAlmostEqual(q[col], scale*p[col])
        data = list(series(b, -.1, 2.1, 2))
        self.assertEqual([p['state'] for p in data].count('entry'), 3)
        self.assertEqual([p['state'] for p in data].count('exit'), 2)
        self.assertEqual(sorted(set(p['time_s'] for p in data)), [p['time_s'] for p in data])

    def test_bad_inputs(self):
        for vals in [(2, 10, 40), (4.5, 10, 40), (4, 0, 20), (4, 2, -3),
                     (4, float('inf'), 60), (4, 2, float('nan'))]:
            with self.assertRaises(ValueError):
                Geneva(*vals)
        model = Geneva(4, 80, 60)
        for lo, hi, n in [(0, -1, 2), (0, 1, 0), (0, float('inf'), 100)]:
            with self.assertRaises(ValueError):
                list(series(model, lo, hi, n))


if __name__ == '__main__':
    unittest.main()
