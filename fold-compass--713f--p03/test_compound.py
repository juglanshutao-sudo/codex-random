import unittest

import numpy as np

from compound import yaw_blocks
from fold import diagnose, profile, simulate


class FoldHistory(unittest.TestCase):
    def test_common_yaw_is_coordinate_rotation(self):
        start = simulate('pre',12)
        end = yaw_blocks(start, -31)
        np.testing.assert_allclose(profile(start)[0], profile(end)[0], atol=2e-15)
        np.testing.assert_array_equal(end.strike, (start.strike-31)%360)

    def test_differential_yaw_moves_peak_and_oracle_restores_it(self):
        start = simulate('pre',24,rms=0)
        yaws = np.where(start.strike == 0, 30, -30)
        end = yaw_blocks(start, yaws)
        self.assertLess(diagnose(profile(end)[0])['peak'],90)
        restored = yaw_blocks(end, -yaws)
        self.assertEqual(diagnose(profile(restored)[0])['peak'],100)
        np.testing.assert_allclose(start.obs, restored.obs, atol=2e-15)
        np.testing.assert_array_equal(start.strike, restored.strike)


if __name__ == '__main__':
    unittest.main()
