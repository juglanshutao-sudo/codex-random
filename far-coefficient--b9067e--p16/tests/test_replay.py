import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from far import decimal_wire, lookup, parse_case
from replay import Mismatch, replay


ROOT = Path(__file__).resolve().parents[1]
CASE = ([2, 5, -1, 3], [3, -2, 0, 4], 8, 5)


class Reports(unittest.TestCase):
    def test_genuine_both_encodings(self):
        for case in (CASE, ([7, 1, 5], [2, 0, 0], 8, 0), ([7, 1, 5], [2, 0, 0], 8, 1),
                     ([4], [0], 2, 100), ([-7], [-1], 2**77, 10**100)):
            report = lookup(*case, trace=True)
            for output in (report, decimal_wire(report)):
                self.assertEqual(replay(case, output), (case[-1].bit_length(), report["value"]))

    def test_tamper_both_encodings(self):
        for exact in (True, False):
            mutations = [
                ("index", None, "1", r"round 2.index"),
                ("bit", None, "1" if exact else 1, r"round 2.bit"),
                ("mirror_q", 0, "3" if exact else 3, r"round 2.mirror_q\[0\]"),
                ("numerator_product", 1, "0" if exact else 0, r"round 2.numerator_product\[1\]"),
                ("denominator_product", 1, "1" if exact else 1, r"round 2.denominator_product\[1\]"),
                ("odd_denominator_zero", None, 1, r"round 2.odd_denominator_zero"),
                ("p", 0, False, r"round 2.p\[0\]"),
                ("q", 0, 1 if exact else "1", r"round 2.q\[0\]"),
            ]
            for field, pos, value, message in mutations:
                with self.subTest(exact=exact, field=field):
                    output = lookup(*CASE, trace=True)
                    report = decimal_wire(output) if exact else output
                    row = report["trace"][1]
                    if pos is None:
                        row[field] = value
                    else:
                        row[field][pos] = value
                    self.assertTrue(report["verification"]["match"])
                    self.assertEqual(report["value"], "7" if exact else 7)
                    with self.assertRaisesRegex(Mismatch, message):
                        replay(CASE, report)

    def test_external_case_and_witness(self):
        output = lookup(*CASE, trace=True)
        for case, field in ((CASE[:-1] + (4,), "index"),
                            (([10, 6, -1, 3], *CASE[1:]), "initial"),
                            ((CASE[0], [2, -2, 0, 4], *CASE[2:]), "coefficients"),
                            ((CASE[0], CASE[1], 16, CASE[3]), "modulus")):
            with self.subTest(field=field), self.assertRaisesRegex(Mismatch, f"report.{field}"):
                replay(case, output)
        for path in (("start", "p", 0), ("terminal", "p", 1), ("verification", "weights", 1)):
            tampered = json.loads(json.dumps(lookup(*CASE, trace=True)))
            tampered[path[0]][path[1]][path[2]] += 1
            with self.subTest(path=path), self.assertRaisesRegex(Mismatch, f"report.{path[0]}.{path[1]}"):
                replay(CASE, tampered)

    def test_incomplete_reports(self):
        no_trace = lookup(*CASE)
        with self.assertRaisesRegex(Mismatch, "missing trace"):
            replay(CASE, no_trace)
        report = lookup(*CASE, trace=True)
        report["trace"].pop()
        with self.assertRaisesRegex(Mismatch, "expected 3 rounds"):
            replay(CASE, report)
        report = lookup(*CASE, trace=True)
        del report["trace"][2]["q"]
        with self.assertRaisesRegex(Mismatch, "round 3.q"):
            replay(CASE, report)

    def test_precision_contract(self):
        data = dict(initial=["-1152921504606846977"], coefficients=["-1"], modulus="1152921504606846979", index="3")
        as_file = lambda: io.StringIO(json.dumps(data))
        with self.assertRaises(ValueError):
            parse_case(as_file())
        a, c, m, n = parse_case(as_file(), exact=True)
        self.assertEqual((a, c, m, n), ([-1152921504606846977], [-1], 1152921504606846979, 3))
        for raw in ("1.0", "2e8", True, "01", "+7", "１２", "", [0]):
            data["initial"] = [raw]
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_case(as_file(), exact=True)

    def test_cli_override_encoding_errors(self):
        case = "examples/wide-integers.json"
        def run(script, *args, data=None):
            return subprocess.run([sys.executable, "-B", script, *args], cwd=ROOT,
                                  text=True, input=data, capture_output=True)
        saved = run("far.py", case, "--trace", "--exact-json", "--index", "5")
        self.assertEqual(saved.returncode, 0, saved.stderr)
        good = run("replay.py", case, "-", "--index", "5", data=saved.stdout)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertIn("PASS: 3 rounds", good.stdout)
        wrong = run("replay.py", case, "-", data=saved.stdout)
        self.assertEqual(wrong.returncode, 1)
        self.assertIn("report.index", wrong.stderr)
        for invalid in ("}", '{"index":"5","index":"6"}'):
            bad = run("replay.py", case, "-", data=invalid)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, "")
