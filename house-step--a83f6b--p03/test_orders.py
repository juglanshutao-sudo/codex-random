import unittest

from order_study import compare


class PriorityOrderTests(unittest.TestCase):
    def test_fixed_labels_when_weights_repeat(self):
        records = compare([1, 4, 4], 3)
        self.assertEqual({name for name, row in records.items() if row["losers"]}, {"ABC", "ACB"})
        self.assertEqual(records["CBA"]["before"], (0, 1, 2))
        self.assertEqual(records["CBA"]["after"], (0, 2, 2))

    def test_loss_hidden_by_baseline(self):
        records = compare([1, 4, 4], 5)
        self.assertEqual(records["ABC"]["losers"], "")
        self.assertTrue(any(row["losers"] for row in records.values()))

    def test_strict_loss_survives_every_order(self):
        records = compare([1, 3, 5], 4)
        self.assertEqual([v["losers"] for v in records.values()], ["A"]*6)
