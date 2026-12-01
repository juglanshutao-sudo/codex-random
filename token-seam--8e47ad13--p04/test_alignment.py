import importlib.util
from itertools import product
import unittest

from probe import brute


class AlignmentTest(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("alignment"), "alignment engine unavailable")
        import alignment
        self.engine = alignment

    def test_exhaustive_minimum(self):
        strings = [s for n in range(5) for s in product(("east", "西"), repeat=n)]
        different = 0
        for old in strings:
            for new in strings:
                expected = brute(old, new)
                scripts = [algorithm(old, new) for algorithm in (self.engine.full, self.engine.seam)]
                for script in scripts:
                    self.assertEqual(self.engine.replay(old, script), list(new))
                    self.assertEqual(self.engine.cost(script), expected, (old, new, script))
                different += scripts[0] != scripts[1]
        self.assertGreater(different, 0)

    def test_rectangular_both_orientations(self):
        short = ["open", "west"]
        long = ["open"] * 83 + ["west"]
        for source, target in ((short, long), (long, short)):
            script = self.engine.seam(source, target)
            self.assertEqual(self.engine.replay(source, script), target)
            self.assertEqual(self.engine.cost(script), 82)

    def test_invalid_scripts(self):
        for broken in ([(None, None)], [("wrong", "word")], [], [("a", "a"), ("extra", None)]):
            with self.assertRaises(ValueError):
                self.engine.replay(["a"], broken)

if __name__ == "__main__":
    unittest.main()
