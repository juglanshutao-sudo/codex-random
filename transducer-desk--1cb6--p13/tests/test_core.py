import unittest

from desk.core import Arc, Machine, compose, run


class Tails(unittest.TestCase):
    def test_tail_changes_downstream_state_and_then_emits_its_tail(self):
        left = Machine("L", "s", {"s": {"a": Arc("p", "")}, "p": {}}, {"p": "xy"})
        right = Machine("R", "i", {"i": {"x": Arc("h", "<")}, "h": {"y": Arc("f", "Y")}, "f": {}}, {"f": ">"})
        product, pairs = compose(left, right)
        self.assertEqual(set(pairs.values()), {("s", "i"), ("p", "i")})
        self.assertEqual(run(product, "a").output, "<Y>")
        self.assertIsNone(run(product, "").output)
        self.assertIsNone(run(product, "aa").output)

    def test_partial_middle_chunk_omits_whole_arc(self):
        left = Machine("L", "s", {"s": {"a": Arc("s", "xy")}}, {"s": ""})
        right = Machine("R", "i", {"i": {"x": Arc("i", "?")}}, {"i": ""})
        product, _ = compose(left, right)
        self.assertEqual(product.arcs[product.start], {})
        self.assertEqual(run(product, "").output, "")
        self.assertIsNone(run(product, "a").output)
