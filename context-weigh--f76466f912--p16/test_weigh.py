import itertools
import math
import random
import subprocess
import sys
import unittest
from unittest.mock import patch
from fractions import Fraction
from pathlib import Path

from model import ContextTree
from oracle import enumerate_models, kt_integral
from weigh import run


def strings(length):
    return ("".join(chars) for chars in itertools.product("01", repeat=length))


class WeighTests(unittest.TestCase):
    def test_enumerated_marginals(self):
        checked = 0
        for depth, expected_count in enumerate((1, 2, 5, 26)):
            for history in strings(depth):
                for length in range(4):
                    for bits in strings(length):
                        result = run(history, bits, "audit", trace=False)
                        report = result["audit"]
                        self.assertEqual(report["prior_sum"], 1)
                        self.assertEqual(report["model_count"], expected_count)
                        self.assertEqual(sum(m["posterior"] for m in report["models"]), 1)
                        root_stop = sum(m["posterior"] for m in report["models"] if m["leaves"] == ("",))
                        self.assertEqual(root_stop, result["root"]["stop_posterior"])
                        checked += 1
        self.assertEqual(checked, 225)

    def test_runtime_forecast_audit(self):
        for bits, p1 in [("001", Fraction(3, 10)), ("100", Fraction(3, 8))]:
            report = run("01", bits, "audit", trace=False)["audit"]
            self.assertEqual(report["marginal"], Fraction(5, 64))
            for key, expected in [("prior_sum", 1), ("marginal", Fraction(5, 64)),
                                  ("next_p0", 1-p1), ("next_p1", p1)]:
                self.assertEqual(report["checks"][key]["enumerated"], expected)
                self.assertTrue(report["checks"][key]["matches"])
        with patch.object(ContextTree, "predict", return_value=(Fraction(5, 8), Fraction(3, 8))):
            with self.assertRaisesRegex(ArithmeticError, "next_p0.*7/10.*next_p1.*3/10"):
                run("01", "001", "audit", trace=False)

    def test_depth_forecast_and_independent_groups(self):
        for history, bits in (("", ""), ("101", ""), ("01", "001"), ("01", "100"), ("100", "101001")):
            out = run(history, bits, "audit", trace=False)
            depth_rows = out["next_by_depth"]
            self.assertEqual(len(depth_rows), len(history) + 1)
            self.assertEqual(sum(r["mass"] for r in depth_rows), 1)
            for bit in "01":
                key = "p" + bit + "_contribution"
                self.assertEqual(sum(r[key] for r in depth_rows), out["next_p" + bit])
            explicit = out["audit"]["enumerated_by_depth"]
            for row, oracle in zip(depth_rows, explicit):
                self.assertEqual(row["suffix"], oracle["suffix"])
                for key in ("mass", "p0_contribution", "p1_contribution"):
                    self.assertEqual(row[key], oracle[key])
                self.assertEqual(row["p0_contribution"] + row["p1_contribution"], row["mass"])
        uniform = run("101", "")["next_by_depth"]
        self.assertEqual([r["mass"] for r in uniform], [Fraction(1,2), Fraction(1,4),
                                                        Fraction(1,8), Fraction(1,8)])

    def test_audit_rejects_prior_and_depth_misattribution(self):
        def wrong_prior(history, bits):
            terms = enumerate_models(history, bits)
            leaves, prior, likelihood, joint = terms[0]
            terms[0] = leaves, prior/2, likelihood, joint
            return terms

        with patch("weigh.enumerate_models", side_effect=wrong_prior):
            with self.assertRaisesRegex(ArithmeticError, "prior_sum: expected 1, enumerated 3/4"):
                run("01", "001", "audit", trace=False)

        forecast = ContextTree.forecast_by_depth

        def wrong_depth(tree):
            rows = forecast(tree)
            rows[0]["p1_contribution"] -= Fraction(1, 100)
            rows[1]["p1_contribution"] += Fraction(1, 100)
            return rows

        with patch.object(ContextTree, "forecast_by_depth", wrong_depth):
            with self.assertRaisesRegex(ArithmeticError, r"depth\[0\].p1_contribution.*depth\[1\].p1_contribution"):
                run("01", "001", "audit", trace=False)

    def test_trace_depth_and_numerical_parity(self):
        word = "11000101"
        exact, logged = [run("10", word, mode, depth_trace=True) for mode in ("exact", "log")]
        for i, (a, b) in enumerate(zip(exact["steps"], logged["steps"])):
            self.assertEqual(a["depth_before"], run("10", word[:i], trace=False)["next_by_depth"])
            for x, y in zip(a["depth_before"], b["depth_before"]):
                for field in ("mass", "p0_contribution", "p1_contribution"):
                    self.assertAlmostEqual(float(x[field]), y[field], places=12)

    def test_asymmetric_paths_and_each_prefix(self):
        history, bits = "110", "0001011100100101"
        tree = ContextTree(history)
        for i in range(len(bits) + 1):
            row = tree.evidence()
            previous = row["weighted"]
            for bit, predicted in zip("01", tree.predict()):
                enlarged = sum(m[3] for m in enumerate_models(history, bits[:i] + bit))
                self.assertEqual(enlarged / previous, predicted)
            if i < len(bits):
                tree.observe(bits[i])

    def test_zero_depth_closed_form(self):
        for length in range(12):
            for a in range(length + 1):
                bits = "0" * a + "1" * (length-a)
                out = run("", bits, trace=False)
                self.assertEqual(out["root"]["weighted"], kt_integral(a, length-a))
                self.assertEqual(out["next_p0"], Fraction(2*a+1, 2*length+2))
                self.assertEqual(out["root"]["split_posterior"], 0)
                self.assertEqual(out["root"]["stop_posterior"], 1)

    def test_trace_chain_normalization_and_counting(self):
        for history in ("", "0", "0101", "101001"):
            bits = "001011011010011001"
            out = run(history, bits, nodes=True)
            joint = Fraction(1)
            for row in out["steps"]:
                self.assertEqual(row["p0_before"] + row["p1_before"], 1)
                joint *= row[f"p{row['observed']}_before"]
                self.assertEqual(row["stop_after"] + row["split_after"], 1)
            self.assertEqual(joint, out["root"]["weighted"])
            self.assertAlmostEqual(sum(r["loss_bits"] for r in out["steps"]), out["loss_bits"], places=9)
            for row in out["nodes"]:
                suffix = row["suffix"]
                selected = [b for i, b in enumerate(bits) if (history+bits[:i]).endswith(suffix)]
                self.assertEqual((row["zero"], row["one"]), (selected.count("0"), selected.count("1")))
                self.assertEqual(row["weighted"], row["stop_joint"] + (row["split_joint"] or 0))

    def test_empty_and_initial_history(self):
        out = run("0101", "")
        self.assertEqual(out["root"]["zero"] + out["root"]["one"], 0)
        self.assertEqual(out["root"]["weighted"], 1)
        self.assertEqual(out["loss_bits"], 0)
        self.assertIsNone(out["bits_per_observation"])
        self.assertEqual(out["steps"], [])
        self.assertEqual(out["next_p0"], Fraction(1, 2))
        self.assertNotEqual(run("1", "00")["root"]["weighted"], run("0", "00")["root"]["weighted"])

    def test_exact_log_agreement(self):
        rng = random.Random(9138)
        for history in ("", "1", "100", "1101001"):
            bits = "".join(str(rng.randrange(2)) for _ in range(256))
            exact, log = [run(history, bits, mode) for mode in ("exact", "log")]
            self.assertAlmostEqual(exact["loss_bits"], log["loss_bits"], places=10)
            for a, b in zip(exact["steps"], log["steps"]):
                for key in ("p0_before", "p1_before", "split_after"):
                    self.assertAlmostEqual(float(a[key]), b[key], places=10)

    def test_long_underflow(self):
        rng = random.Random(56819)
        bits = "".join(str(rng.randrange(2)) for _ in range(16_384))
        out = run("11001100", bits, "log", trace=False)
        self.assertTrue(math.isfinite(out["loss_bits"]))
        self.assertGreater(out["loss_bits"], 10_000)
        self.assertEqual(2 ** out["root"]["weighted"], 0)
        self.assertAlmostEqual(out["next_p0"] + out["next_p1"], 1, places=10)
        self.assertGreater(min(out["next_p0"], out["next_p1"]), 0)

    def test_limits_and_cli_error(self):
        for history, bits, mode in [("0"*25, "", "log"), ("", "abc", "exact"),
                                    ("10", "0"*513, "exact"), ("1000", "", "audit")]:
            with self.assertRaises(ValueError):
                run(history, bits, mode)
        cli = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("weigh.py")),
                              "audit", "--history", "x", "--bits", ""], capture_output=True, text=True)
        self.assertEqual(cli.returncode, 2)
        self.assertIn("history", cli.stderr)


if __name__ == "__main__":
    unittest.main()
