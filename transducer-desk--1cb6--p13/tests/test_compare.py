from itertools import product
import random
import unittest

from desk.core import Arc, Machine, run
from desk.compare import compare
from test_differential import generate


class Equivalent(unittest.TestCase):
    def machine(self, rows, finals):
        return Machine("M", "s", rows, finals)

    def test_shifted_outputs_and_dead_paths(self):
        a = self.machine({"s": {"x": Arc("h", "X"), "z": Arc("d", "junk")}, "h": {"x": Arc("h", "X")}, "d": {}}, {"s": "", "h": ""})
        b = self.machine({"s": {"x": Arc("h", "")}, "h": {"x": Arc("h", "X")}}, {"s": "", "h": "X"})
        self.assertTrue(compare(a, b).equivalent)
        b.finals["h"] = "Y"
        self.assertEqual(compare(a, b).witness, "x")

    def test_cycle_delays_need_common_accepting_suffix(self):
        # The old path 'q' agrees. Cycle 'axq' must be distinguished.
        a = self.machine({"s": {"a": Arc("h", "A"), "q": Arc("f", "")}, "h": {"x": Arc("s", "X")}, "f": {}}, {"f": ""})
        b = self.machine({"s": {"a": Arc("h", ""), "q": Arc("f", "")}, "h": {"x": Arc("s", "")}, "f": {}}, {"f": ""})
        d = compare(a, b)
        self.assertEqual((d.reason, d.witness, d.left_output, d.right_output), ("output", "axq", "AX", ""))

    def test_empty_domain_and_eof_witness(self):
        a, b = self.machine({"s": {}}, {}), self.machine({"s": {}}, {})
        self.assertTrue(compare(a, b).equivalent)
        b.finals["s"] = ""
        self.assertEqual(compare(a, b).witness, "")
        self.assertEqual(compare(b, a).reason, "domain")

    def test_random_comparisons_and_concrete_witness(self):
        rng = random.Random(132)
        bounded = ["".join(w) for n in range(6) for w in product("ab", repeat=n)]
        for _ in range(300):
            a, b = generate(rng, "ab", "xy"), generate(rng, "ab", "xy")
            result = compare(a, b)
            if result.equivalent:
                self.assertTrue(all(run(a, w).output == run(b, w).output for w in bounded))
            else:
                self.assertNotEqual(run(a, result.witness).output, run(b, result.witness).output)
            self.assertEqual(compare(b, a).equivalent, result.equivalent)
            self.assertTrue(compare(a, a).equivalent)
