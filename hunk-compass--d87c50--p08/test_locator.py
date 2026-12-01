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
