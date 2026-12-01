import unittest
from seam_atlas import split_line


class SeamTests(unittest.TestCase):
    def split(self, positions):
        return split_line(positions, "/coordinates")

    def test_rfc_and_reverse(self):
        line = [[170, 45], [-170, 45]]
        expected = [[[170, 45], [180, 45]], [[-180, 45], [-170, 45]]]
        self.assertEqual(self.split(line)[0], expected)
        self.assertEqual(self.split(line[::-1])[0], [p[::-1] for p in expected[::-1]])

    def test_seam_walk(self):
        line = [[170, 4], [-180, 3], [180, 2], [-170, 1]]
        parts, cuts = self.split(line)
        self.assertEqual(parts, [[[170, 4], [180, 3], [180, 2]], [[-180, 2], [-170, 1]]])
        self.assertEqual((cuts[0]["edge"], cuts[0]["fraction"]), (2, 0))

    def test_touch_and_start(self):
        for raw, result in [
            ([[178, 1], [-180, 2], [178, 3]], [[178, 1], [180, 2], [178, 3]]),
            ([[180, 0], [-180, 1], [-178, 2]], [[-180, 0], [-180, 1], [-178, 2]]),
            ([[180, 0], [-180, 0]], [[180, 0], [180, 0]]),
            ([[-180, 0], [0, 1]], [[-180, 0], [0, 1]]),
        ]:
            self.assertEqual(self.split(raw), ([result], []))

    def test_altitude(self):
        parts, cuts = self.split([[177, 3, 10], [-179, 7, 30]])
        self.assertEqual(parts[0][-1], [180, 6, 25])
        self.assertEqual(parts[1][0], [-180, 6, 25])
        self.assertEqual(cuts[0]["fraction"], .75)
