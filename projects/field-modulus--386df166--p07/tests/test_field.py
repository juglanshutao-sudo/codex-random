import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = (ROOT / "examples/controls.min").read_text()
HEADER = FIXTURE[:FIXTURE.index("2024-")]


def block(layout, samples):
    head = HEADER.replace("DHZF", layout)
    for old, new in zip(("TSTD", "TSTH", "TSTZ", "TSTF"), (f"_COL{i}" for i in range(4))):
        head = head.replace(old, new)
    for i, component in enumerate(layout):
        head = head.replace(f"_COL{i}", "TST" + component)
    return head + "".join(f"2024-02-29 00:{i:02}:00.000 060 {v}\n" for i, v in enumerate(samples))


def invoke(data, *options):
    return subprocess.run([sys.executable, str(ROOT / "field_modulus.py"), "-", *options],
                          text=True, input=data, capture_output=True)


def report(data, *options):
    result = invoke(data, *options)
    if result.returncode:
        raise AssertionError(result.stderr)
    return list(csv.DictReader(io.StringIO(result.stdout))), json.loads(result.stderr)


class Closure(unittest.TestCase):
    def test_exact_thresholds(self):
        cases = ("499.900", "500.100", "499.899", "500.101")
        for layout, vector in (("XYZF", "180 240 400"), ("HDZF", "300 0 400")):
            rows, _ = report(block(layout, [vector + " " + f for f in cases]),
                             "--tolerance", "0.1", "--f-source", "independent")
            self.assertEqual([r["quality"] for r in rows], ["within", "within", "exceeds", "exceeds"])

    def test_provenance(self):
        for origin, expected in (("unknown", "provenance_unknown"), ("calculated", "dependent"),
                                  ("independent", "within")):
            rows, _ = report(block("XYZF", ["3 4 0 5"]), "--f-source", origin)
            self.assertEqual(rows[0]["quality"], expected)

    def test_g_and_fill(self):
        rows, _ = report(block("XYZG", ["3 4 0 -2", "3 4 99999.90 -50000", "3 4 0 88888.80"]))
        self.assertEqual([r["difference_nt"] for r in rows], ["-2.000000", "", ""])
        self.assertEqual(rows[1]["indicators"], "Z=missing")
        self.assertEqual(rows[2]["indicators"], "G=unobserved")

    def test_header_time_and_bad_numbers(self):
        data = block("XYZF", ["3 4 0 5"])
        for bad in [data.replace("TSTX", "TSTH"), data.replace(" 060 ", " 061 "),
                    data.replace(" 0 5", " NaN 5"), data.replace("Definitive", "Variation")]:
            result = invoke(bad)
            self.assertEqual((result.returncode, result.stdout), (2, ""))
            self.assertIn("line ", result.stderr)
        rows, _ = report(data.replace("00:00:00.000", "24:00:00.000"))
        self.assertEqual(rows[0]["time"], "24:00:00.000")

    def test_missing_d_and_near_sentinels(self):
        rows, _ = report(block("DHZF", ["99999.99 3 4 5", "5400 3 4 88888.81"]))
        self.assertEqual((rows[0]["x_nt"], rows[0]["vector_nt"]), ("", "5.000000"))
        self.assertEqual(rows[1]["reported_f_nt"], "88888.810000")
        self.assertEqual(rows[1]["y_nt"], "3.000000")

    def test_schema_switches_and_peak(self):
        first = block("HDZF", ["300 5400 400 499.9"])
        second = block("XYZG", ["180 240 400 -3.5", "0 0 99999.00 -50000"]).replace("TST", "ABC")
        rows, summary = report(first + second, "--f-source", "independent")
        self.assertEqual([(r["block"], r["station"], r["reported"]) for r in rows],
                         [("1", "TST", "HDZF"), ("2", "ABC", "XYZG"), ("2", "ABC", "XYZG")])
        self.assertEqual(summary["blocks"][1]["peak_assessed"]["difference_nt"], -3.5)
        self.assertEqual(summary["blocks"][1]["quality"], {"exceeds": 1, "unavailable": 1})
        self.assertEqual(rows[2]["reported_g_nt"], "-50000.000000")
        unknown, summary = report(first)
        self.assertEqual(unknown[0]["quality"], "provenance_unknown")
        self.assertIsNone(summary["blocks"][0]["peak_assessed"])

    def test_bad_later_block_is_atomic(self):
        first = block("XYZF", ["3 4 0 5"])
        for bad in (HEADER, HEADER.replace("TSTZ", "TSTX"), first.replace("IAGA CODE", "OtherCode")):
            result = invoke(first + bad)
            self.assertEqual((result.returncode, result.stdout), (2, ""))

    def test_sentinel_spelling(self):
        rows, _ = report(block("XYZF", ["+99999.90 88888.88 88888.81 99999.91"]))
        self.assertEqual(rows[0]["indicators"], "X=missing|Y=unobserved")
        self.assertEqual(rows[0]["z_nt"], "88888.810000")
        self.assertEqual(invoke(block("XYZF", ["99999. 0 0 3"])).returncode, 2)
