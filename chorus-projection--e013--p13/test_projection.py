import unittest

from chorus import ProjectionError, action_shape


class MergeRules(unittest.TestCase):
    def test_external_sender_can_distinguish_labels(self):
        self.assertEqual(action_shape([("receive", "B", {"yes"}), ("receive", "B", {"no"})]), ("receive", "B"))

    def test_uninformed_sender_cannot_select(self):
        with self.assertRaisesRegex(ProjectionError, "output labels"):
            action_shape([("send", "D", {"go"}), ("send", "D", {"stop"})])

    def test_receives_from_different_peers_conflict(self):
        with self.assertRaisesRegex(ProjectionError, "peer"):
            action_shape([("receive", "A", {"x"}), ("receive", "B", {"y"})])


if __name__ == "__main__":
    unittest.main()
