import unittest
import numpy as np
from seatfield import Room, ORDERS, DIRECT, LATENCY, fit, identity, score, locations


class AcousticTests(unittest.TestCase):
    def test_dense_oracle(self):
        hs = [np.array([1., -.5, .1]), np.array([1., .25])]
        matrices = []
        targets = []
        for h in hs:
            a = np.zeros((len(h) + 3, 4))
            for k in range(4):
                a[k:k+len(h), k] = h
            matrices.append(a)
            y = np.zeros(len(a))
            y[2] = 1.
            targets.append(y)
        a = np.vstack(matrices + [np.sqrt(.04) * np.eye(4)])
        y = np.concatenate(targets + [np.zeros(4)])
        np.testing.assert_allclose(fit(hs, 4, 2), np.linalg.lstsq(a, y, rcond=None)[0])

    def test_direct_only(self):
        r = Room.sample(5)
        h = r.response(r.seat, 0.)
        self.assertAlmostEqual(h[DIRECT], 1.)
        self.assertLess(score(h, identity())["error"], 1.e-22)

    def test_wall_image(self):
        room = Room(np.array([5., 6., 4.]), np.array([1., 2., 1.]), np.array([3., 2., 1.]))
        time, spread, order = room.paths(room.seat)
        wall = np.where((ORDERS == [-1, 0, 0]).all(axis=1))[0][0]
        self.assertEqual(order[wall], 1)
        self.assertAlmostEqual(time[wall], DIRECT + 2 * 8000/343)
        self.assertAlmostEqual(spread[wall], .5)

    def test_calibration_disjoint(self):
        loc = list(locations(Room.sample(1)))
        self.assertEqual(len({(round(x, 5), round(y, 5)) for _, _, x, y, _ in loc}), 21)

    def test_repeated_measurement_keeps_regularization(self):
        h = [np.array([1., 0., .7])]
        np.testing.assert_allclose(fit(h, 5, 1), fit(h * 5, 5, 1), atol=1.e-12)


if __name__ == "__main__":
    unittest.main()
