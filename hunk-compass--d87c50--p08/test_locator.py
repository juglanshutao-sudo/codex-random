import unittest
from compass import candidates


class LocatorTests(unittest.TestCase):
    def test_full_context_relocates(self):
        self.assertEqual(candidates([b"x", b"y", b"a", b"b", b"c", b"d"], [b"a", b"b", b"c"]), [3])

    def test_overlapping_matches_are_distinct(self):
        self.assertEqual(candidates([b"a", b"a", b"a"], [b"a", b"a"]), [1, 2])

    def test_changed_context_fails(self):
        self.assertEqual(candidates([b"a", b"b", b"C"], [b"a", b"b", b"c"]), [])

    def test_empty_anchor_cannot_locate(self):
        self.assertEqual(candidates([b"a"], []), [])


class SearchRegressionTests(unittest.TestCase):
    def test_every_small_binary_line_sequence(self):
        from itertools import product
        from bench_locator import v1_candidates

        patterns = [list(seq) for length in range(6) for seq in product((b"a\n", b"b\n"), repeat=length)]
        for length in range(8):
            for sequence in product((b"a\n", b"b\n"), repeat=length):
                source = list(sequence)
                for anchor in patterns:
                    self.assertEqual(candidates(source, anchor), v1_candidates(source, anchor), (source, anchor))

    def test_linear_work_on_long_shared_prefix(self):
        from bench_locator import comparisons

        source = [b"repeat\n"] * 1023 + [b"end\n"]
        anchor = [b"repeat\n"] * 127 + [b"end\n"]
        result, equalities = comparisons(candidates, source, anchor)
        self.assertEqual(result, [897])
        self.assertLessEqual(equalities, 4 * (len(source) + len(anchor)))
