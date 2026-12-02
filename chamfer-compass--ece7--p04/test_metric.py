import unittest

import metric


class MetricTest(unittest.TestCase):
    def test_integer_paths_match_closed_forms_at_every_vertex(self):
        for mask in metric.MASKS.values():
            sources = [(1, 4), (9, 1)]
            values, edges = metric.transform(12, 7, sources, mask)
            self.assertGreater(edges, 0)
            for y in range(7):
                for x in range(12):
                    expected = min(mask.ticks(x-a, y-b) for a, b in sources)
                    self.assertEqual(values[12*y+x], expected)

    def test_knight_and_threshold_examples(self):
        mask = metric.MASKS["5-7-11"]
        self.assertEqual(mask.ticks(2, 1), 11)
        self.assertEqual(mask.ticks(1, 5), 26)
        self.assertEqual(metric.MASKS["5-7"].ticks(2, 1), 12)


if __name__ == "__main__":
    unittest.main()
