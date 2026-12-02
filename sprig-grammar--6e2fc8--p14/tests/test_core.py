import unittest


class Mechanics(unittest.TestCase):
    def test_nested_frames_rotate_the_child_origin(self):
        import sprig
        parent = sprig.frame(12, 20, 90, 2, 3)
        child = sprig.frame(4, 5, 0, 1, -1)
        matrix = sprig.compose(parent, child)
        # (1,2) -> (5,3) -> (10,9) -> (-9,10) -> (3,30).
        a, b, c, d, e, f = matrix
        self.assertAlmostEqual(a + 2*c + e, 3)
        self.assertAlmostEqual(b + 2*d + f, 30)

    def test_weighted_intervals(self):
        import sprig
        rows = [(2, 'a'), (5, 'b'), (1, 'c')]
        self.assertEqual([sprig.choose(rows, x) for x in range(8)], list('aabbbbbc'))

if __name__ == '__main__':
    unittest.main()
