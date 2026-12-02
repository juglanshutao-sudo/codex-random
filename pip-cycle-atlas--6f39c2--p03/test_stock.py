import unittest

from atlas import solve
from stock import survey


class InventoryTests(unittest.TestCase):
    def test_empty_complement(self):
        self.assertEqual(solve(2, 3, 10, True)["complement"]["status"], "empty-domain")

    def test_constant_rows_and_irregular_stock(self):
        report = survey([2,2,2,2,2], 4)
        self.assertGreater(report['edges'], 0)
        self.assertEqual(report['changed_edges'], 0)
        self.assertGreater(survey([1,1,3,2,1], 3)['changed_edges'], 0)
