import csv
from decimal import Decimal as D
import gzip
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from spool import InputError, analyze

ROOT = Path(__file__).parent
EXAMPLE = ROOT / "examples"


def test_input(text, available="1"):
    return analyze(io.StringIO(text), D("1.75"), D("1.24"), D(available))


class SpoolTests(unittest.TestCase):
    def test_absolute_and_relative(self):
        for filename in ("absolute.gcode", "relative.gcode"):
            rows = []
            with (EXAMPLE / filename).open() as f:
                r = analyze(f, D("1.75"), D("1.24"), D(1), rows.append)
            self.assertEqual([v["fresh_mm"] for v in rows if v["command"] == "G1"],
                             ["10", "0", "0", "0", "3", "0", "1"])
            self.assertEqual((r["fresh_mm"], r["positive_mm"]), ("14", "21"))
            self.assertEqual(rows[3]["debt_mm"], "5")

    def test_override_clearing_and_logical_position(self):
        r = test_input("G91\nM82\nG1E8\nG1E9\nG91\nG1E3\nM83\nG1E1\nG90\nG1E14\n")
        self.assertEqual(r["fresh_mm"], "14")

    def test_first_strict_crossing_keeps_decimal_precision(self):
        sample = "M83\nG1E12\nG1E-4\nG1E2\nG92E20\nG1E2\nG1E1\nG1E-5"
        full = test_input(sample)["fresh_g"]
        self.assertEqual(test_input(sample, full)["status"], "enough")
        short = test_input(sample, str(D(full) - D("0.000000000001")))
        self.assertEqual(short["first_short"]["line"], 7)
        self.assertEqual(short["final_retraction_debt_mm"], "5")

    def test_zero_and_layer_attribution(self):
        result = test_input(";LAYER_CHANGE\ng1 e0\n;LAYER_CHANGE\ng1 e5", "0")
        self.assertEqual(result["first_short"]["line"], 4)
        self.assertEqual([(s["layer"], s["fresh_mm"]) for s in result["segments"]],
                         [("0", "0"), ("1", "5")])

    def test_unsupported_fails_with_line_number(self):
        for command in ["G10", "G11", "M209 S1", "T1", "M104 T1 S170", "M200 D1.75",
                        "M221 S95", "G20", "M600", "M701", "M702", "G92.1", "M32", "G1 E"]:
            with self.subTest(command=command), self.assertRaisesRegex(InputError, "line 2"):
                test_input("G1 E1\n" + command)

    def test_no_valid_moves(self):
        with self.assertRaisesRegex(InputError, "no supported extrusion"):
            test_input("; G1 E100\nG1 X10")

    def test_cli_trace_and_failed_write_are_atomic(self):
        with tempfile.TemporaryDirectory() as t:
            trace = Path(t) / "ledger.csv"
            cmd = [sys.executable, "-B", str(ROOT / "spool.py"), "--available", "0.04",
                   "--density", "1.24", "--diameter", "1.75", "--trace", str(trace)]
            ok = subprocess.run([*cmd, str(EXAMPLE / "relative.gcode")], capture_output=True)
            self.assertEqual(ok.returncode, 1)
            with trace.open() as f:
                self.assertEqual(list(csv.DictReader(f))[-1]["total_mm"], "14")
            saved = trace.read_bytes()
            no = subprocess.run([*cmd, str(EXAMPLE / "firmware-retract.gcode")], capture_output=True)
            self.assertEqual(no.returncode, 2)
            self.assertIn(b"line 4", no.stderr)
            self.assertEqual(trace.read_bytes(), saved)

    def test_full_public_cura_file_with_independent_frontier_oracle(self):
        content = gzip.decompress((EXAMPLE / "bp_case.gcode.gz").read_bytes())
        self.assertEqual(hashlib.sha256(content).hexdigest(),
                         "c1d9f5c43a69e46bc8e19cd615af0f319d1afb6c5517e94b609d20ac49652dbd")
        lines = content.decode().splitlines()
        # This file has two absolute epochs separated by G92 resets, then a relative tail.
        # Track the actual physical coordinate and a changing origin; no retraction ledger here.
        relative = False
        physical = origin = high = D(0)
        first = None
        factor = D("3.141592653589793238462643383") * D("2.85") ** 2 * D("1.24") / 4000
        for i, line in enumerate(lines, 1):
            parts = line.partition(";")[0].split()
            if not parts:
                continue
            command = parts[0]
            if command in ("G91", "G90"):
                relative = command == "G91"
            e = next((D(p[1:]) for p in parts[1:] if p.startswith("E")), None)
            if e is None:
                continue
            if command == "G92":
                origin = physical - e
            elif command == "G1":
                physical = physical + e if relative else origin + e
                high = max(high, physical)
                if first is None and high * factor > 10:
                    first = i
        result = analyze(lines, D("2.85"), D("1.24"), D(10))
        self.assertEqual((high, first), (D("1407.43451"), 43253))
        self.assertEqual((D(result["fresh_mm"]), result["first_short"]["line"]), (high, first))
        self.assertEqual(sum(D(s["fresh_mm"]) for s in result["segments"]), high)
        self.assertEqual(len(result["segments"]), 71)


if __name__ == "__main__":
    unittest.main()
