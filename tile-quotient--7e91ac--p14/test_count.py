import itertools
import unittest
from tile import analyze, compare, verify, count_classes


class CountTests(unittest.TestCase):
    def test_json_style_api(self):
        rows = ["AB", "BA"]
        norm = analyze(rows)["canonical"]
        self.assertTrue(verify(tuple(rows), norm, compare(rows, norm)))
        for invalid in [[], ["A", "BB"], ["\t"], "AB", [23]]:
            with self.assertRaises(ValueError):
                analyze(invalid)

    def test_burnside_vs_full_partition(self):
        for w, h, colors in ((1, 1, 3), (2, 3, 2), (3, 3, 2), (3, 1, 3)):
            unique = set()
            for cells in itertools.product("ABC"[:colors], repeat=w*h):
                rows = ["".join(cells[i:i+w]) for i in range(0, w*h, w)]
                unique.add(tuple(analyze(rows)["canonical"]))
            result = count_classes(w, h, colors)
            self.assertEqual(result["classes"], len(unique))
            self.assertEqual(sum(result["cycle_histogram"].values()), result["group_order"])
