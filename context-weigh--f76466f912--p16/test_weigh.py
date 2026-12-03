import itertools
import math
import random
import subprocess
import sys
import unittest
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
