import copy
import unittest
import orbit
from check import verify


def model(initial, program):
    return {"initial": initial, "program": program}


class Verdicts(unittest.TestCase):
    def case(self, initial, program, steps, cells, outcome, end, witness=None):
        cert = orbit.run(model(initial, program), steps, cells)
        self.assertEqual((outcome, end, witness),
                         (cert["outcome"], cert["steps"], cert["repeat_from"]))
        verify(cert)
        return cert

    def test_empty_or_halt_at_budget(self):
        self.case("", [""], 0, 0, "halt", 0)
        self.case("1", ["1", ""], 2, 1, "halt", 2)

    def test_nonempty_exact_state(self):
        self.case("1", ["1", "1"], 3, 1, "repeat", 3, 1)
        self.case("1", ["1", "1"], 1, 1, "step_limit", 1)

    def test_growth_and_priority(self):
        self.case("1", ["11"], 9, 3, "cell_limit", 2)
        self.case("1", ["11"], 2, 3, "step_limit", 2)

    def test_witness_rejects_tampering(self):
        cert = self.case("1", ["1", "1"], 4, 3, "repeat", 3, 1)
        for key, bad in [("repeat_from", 2), ("final", [0, "1"]),
                         ("steps", True), ("outcome", "halt")]:
            changed = copy.deepcopy(cert)
            changed[key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(changed)

    def test_invalid_inputs(self):
        for m, steps, cap in [(model("x", ["1"]), 1, 2),
                              (model("0", []), 1, 2),
                              (model("11", [""]), 1, 1),
                              (model("1", ["1"]), True, 1)]:
            with self.assertRaises(ValueError):
                orbit.run(m, steps, cap)
