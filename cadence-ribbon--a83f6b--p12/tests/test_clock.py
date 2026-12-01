import math
import unittest

from clockwork import frame_at


class ClockTests(unittest.TestCase):
    def test_inverse_is_the_nearest_sample(self):
        for duration in (8, 23.5, 180):
            for drift in (-2.31, 0, 1.75):
                frames = [frame_at(k, 32, drift, duration) for k in range(33)]
                self.assertEqual(frames[0], 0)
                self.assertEqual(frames[-1], round(duration * 44100))
                self.assertTrue(all(b > a for a, b in zip(frames, frames[1:])))
                for k, frame in enumerate(frames):
                    def beat(n):
                        u = n / (44100 * duration)
                        return 32 * u + drift * math.sin(math.pi * u)**2
                    self.assertLessEqual(beat(frame - .50001), k)
                    self.assertGreaterEqual(beat(frame + .50001), k)
