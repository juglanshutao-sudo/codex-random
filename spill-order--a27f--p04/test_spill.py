import unittest
from machine import MASK, checked_run, execute, parse, reference
from spill import experiment_rows


class Evaluation(unittest.TestCase):
    def test_nested_subtractions(self):
        for expr, expected in [("10-(7-2)", 5), ("(1-2)*(8-3)", MASK-4),
                               ("4294967295+1", 0)]:
            for k in (2, 3, 4):
                for order in ("ltr", "su"):
                    _, m = checked_run(parse(expr), k, order)
                    self.assertEqual(m["value"], expected)

    def test_control_shapes(self):
        rows = list(experiment_rows(41, 1, 16))
        pairs = {(r["shape"], r["registers"]): (r["ltr_accesses"], r["su_accesses"])
                 for r in rows}
        self.assertEqual(pairs["left", 2], (0, 0))
        self.assertEqual(pairs["right", 2], (28, 0))
        self.assertEqual(pairs["balanced", 2], (14, 14))

    def test_registers_sufficient(self):
        for order in ("ltr", "su"):
            _, m = checked_run(parse("10-(7-(6-2))"), 4, order)
            self.assertEqual(m["accesses"], 0)

    def test_bounds(self):
        for ops, final in [([("POP", 0)], 0), ([("CONST", 2, 1)], 0),
                           ([("PUSH", 0)], 0), ([("CONST", 0, 1)], 1)]:
            with self.assertRaises(ValueError):
                execute(ops, final, 2)
        for expr in ("True", "2**3", "x(4)", "3 / 0", "2 +"):
            with self.assertRaises(ValueError):
                parse(expr)


if __name__ == "__main__":
    unittest.main()
