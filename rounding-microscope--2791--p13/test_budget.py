import unittest

import microscope as scope


class ErrorBudget(unittest.TestCase):
    def budget(self, op, a, b, mode="even"):
        return scope.trace_operation(scope.E5M2, op, a, b, mode)["budget"]

    def test_finite_cases(self):
        cases = [
            ("sub", "1.125", "1", "even", ("1/8", "0", "-1/8", "0", "-1/8")),
            ("sub", "1.125", "1", "up", ("1/8", "1/4", "1/8", "0", "1/8")),
            ("div", "0x40", "3", "even", ("2/3", "2/3", "0", "-1/24", "-1/24")),
            ("mul", "1.3", "1.3", "even", ("169/100", "25/16", "-51/400", "-1/16", "-19/100")),
            ("add", "1.375", "0.125", "even", ("3/2", "13/8", "1/8", "-1/8", "0")),
        ]
        for op, a, b, mode, expected in cases:
            with self.subTest(op=op, a=a, b=b, mode=mode):
                row = self.budget(op, a, b, mode)
                self.assertEqual(row["status"], "complete")
                self.assertEqual(tuple(row[k] for k in ("ideal", "on_stored", "input_delta",
                                                         "rounding_delta", "total")), expected)

    def test_partial_terms(self):
        for op, a, b, why, ideal, input_delta, total in [
            ("div", "1", "inf", "nonfinite-source", None, None, None),
            ("div", "1", "0", "zero-source-divisor", None, None, None),
            ("div", "1", "1e-12", "zero-stored-divisor", "1000000000000", None, None),
            ("div", "1", "100000", "nonfinite-stored-operand", "1/100000", None, "-1/100000"),
            ("mul", "57344", "2", "nonfinite-result", "114688", "0", None)
        ]:
            with self.subTest(op=op, a=a, b=b):
                row = self.budget(op, a, b)
                self.assertEqual((row["status"], row["reason"]), ("partial", why))
                self.assertEqual((row["ideal"], row["input_delta"], row["total"]), (ideal, input_delta, total))
                self.assertIsNone(row["rounding_delta"])

    def test_cli_trace_surfaces(self):
        import json
        import subprocess
        import sys
        from pathlib import Path

        tool = [sys.executable, "-B", str(Path(scope.__file__))]
        text = subprocess.check_output([*tool, "calc", "--", "div", "1", "-inf"], text=True)
        self.assertIn("infinite-divisor", text)
        self.assertIn("partial error budget: nonfinite-source", text)
        data = json.loads(subprocess.check_output(
            [*tool, "--mode", "all", "--json", "calc", "sub", "1.125", "1"]))
        self.assertEqual([c["budget"]["total"] for c in data["traces"]],
                         ["-1/8", "-1/8", "1/8", "-1/8"])
