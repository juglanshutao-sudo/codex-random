import gc
import importlib.util
import weakref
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

    def test_return_does_not_retain_input_containers(self):
        class Words(list):
            pass

        prior = gc.isenabled()
        gc.disable()
        try:
            for fn in (self.engine.full, self.engine.seam, self.engine.hybrid):
                old, new = Words(["east"] * 4), Words(["west"] * 6)
                old_ref, new_ref = weakref.ref(old), weakref.ref(new)
                script = fn(old, new)
                del old, new, script
                self.assertIsNone(old_ref(), fn.__name__)
                self.assertIsNone(new_ref(), fn.__name__)
        finally:
            gc.collect()
            if prior:
                gc.enable()

    def test_leaf_budgets_preserve_optimum_after_axis_swap(self):
        self.assertTrue(hasattr(self.engine, "hybrid"), "budgeted leaf solver missing")
        strings = [s for n in range(4) for s in product(("east", "西"), repeat=n)]
        for old in strings:
            for new in strings:
                expected = brute(old, new)
                for budget in (4, 8, 64):
                    script = self.engine.hybrid(old, new, budget)
                    self.assertEqual(self.engine.replay(old, script), list(new))
                    self.assertEqual(self.engine.cost(script), expected)
        for invalid in (-1, 0, 3):
            with self.assertRaises(ValueError):
                self.engine.hybrid(["a"], ["b"], invalid)

    def test_invalid_scripts(self):
        for broken in ([(None, None)], [("wrong", "word")], [], [("a", "a"), ("extra", None)]):
            with self.assertRaises(ValueError):
                self.engine.replay(["a"], broken)

if __name__ == "__main__":
    unittest.main()
