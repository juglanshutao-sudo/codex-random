"""Re-run public CLI, parse exported results and check both independent models."""
import csv
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent


def invoke(*args, ok=True):
    result = subprocess.run([sys.executable, "-B", str(HERE / "relay.py"), *args],
                            text=True, capture_output=True)
    if (result.returncode == 0) != ok:
        raise AssertionError(f"unexpected exit {result.returncode}: {result.stderr}")
    return result.stdout if ok else result.stderr


def rows(name):
    with (HERE / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


class EndToEnd(unittest.TestCase):
    def test_known_trace_reopen_binary_and_fraction(self):
        cmd = ["trace", "--grid-bits", "6", "--json"]
        sample = json.loads((HERE / "examples/73-of-64.json").read_text())
        for x in ("0b1.001001", "73/64"):
            self.assertEqual(json.loads(invoke(*cmd, "--x", x)), sample)
        self.assertEqual(sample["direct"]["result"]["value"], "5/4")
        self.assertEqual(sample["chains"]["nearest"]["first"]["result"]["value"], "9/8")
        self.assertEqual(sample["chains"]["nearest"]["second"]["midpoint"], "9/8")
        self.assertEqual(sample["chains"]["nearest"]["signed_ulp"], -1)

    def test_carry_exact_and_odd_last_stage(self):
        def get(x, *options):
            return json.loads(invoke("trace", "--grid-bits", "6", "--x", x, "--json", *options))
        case = get("127/64")["chains"]["nearest"]
        self.assertEqual(case["first"]["result"]["value"], "2")
        self.assertTrue(case["second"]["exact"])
        self.assertEqual(get("1")["chains"]["odd"]["first"]["result"]["value"], "1")
        self.assertEqual(get("73/64", "--final", "odd", "--via", "nearest")
                         ["chains"]["nearest"]["second"]["result"]["value"], "5/4")

    def test_bad_inputs(self):
        cases = [["trace", "--x", x] for x in ("1/0", "4/3", "2", "-1", "0b1.020")]
        cases += [["scan", "--q", "3", "--p", "3"], ["matrix", "--grid-bits", "11"],
                  ["scan", "--grid-bits", "19"]]
        for args in cases:
            with self.subTest(args=args):
                self.assertIn("error:", invoke(*args, ok=False))

    def test_stratified_rates(self):
        result = invoke("scan", "--grid-bits", "6", "--strata", "--check")
        self.assertEqual(result, (HERE / "examples/parity-distance.csv").read_text())
        strata = rows("examples/parity-distance.csv")
        self.assertEqual(sum(int(s["eligible"]) for s in strata), 64)
        counts = json.loads(invoke("scan", "--grid-bits", "6", "--check"))["modes"]
        for mode in ("nearest", "odd"):
            self.assertEqual(sum(int(s[mode + "_fails"]) for s in strata), counts[mode]["count"])
        exact_grid = json.loads(invoke("scan", "--grid-bits", "3", "--check"))["modes"]
        self.assertEqual([v["count"] for v in exact_grid.values()], [0, 0])

    def test_closed_counts_and_grid_boundaries(self):
        expected = [(14, 3, 4, 4092, 8188), (14, 3, 5, 2048, 0),
                    (12, 11, 12, 0, 1024), (12, 11, 13, 0, 0),
                    (6, 3, 6, 4, 0), (6, 3, 7, 0, 0)]
        for g, p, q, nearest, odd in expected:
            data = json.loads(invoke("scan", "--grid-bits", str(g), "--p", str(p),
                                     "--q", str(q), "--check"))
            geometry = data["geometry"]
            for mode, count in (("nearest", nearest), ("odd", odd)):
                row = data["modes"][mode]
                self.assertEqual((row["count"], row["predicted_count"],
                                  row["count_minus_predicted"]), (count, count, 0))
                self.assertEqual(geometry["midpoints"] * geometry["width_per_midpoint"][mode], count)
        out = invoke("matrix", "--baseline", "--check")
        self.assertEqual(out, (HERE / "evidence/v2/matrix-baseline.csv").read_text())
        self.assertTrue(all(int(r["count_minus_predicted"]) == 0
                            for r in csv.DictReader(out.splitlines())))

    def test_all_analytic_interval_endpoints(self):
        output = invoke("matrix", "--analytic-runs", "--check")
        self.assertEqual(output, (HERE / "evidence/failure-runs.csv").read_text())

    def test_ieee_vectors_by_struct(self):
        measured = subprocess.check_output([sys.executable, "-B", str(HERE / "make_ieee_fixtures.py")],
                                           text=True)
        self.assertEqual(measured, (HERE / "examples/binary32-to-binary16.jsonl").read_text())
        cases = [json.loads(line) for line in measured.splitlines()]
        self.assertEqual(len(cases), 28)
        self.assertEqual({r["signed_ulp"] for r in cases}, {-1, 0, 1})
        self.assertIn(("0x3fff", "0x4000"), {(r["direct_binary16"], r["via_binary16"]) for r in cases})

    def test_direct_lookup_on_large_grid(self):
        def lookup(g, q, p, *options):
            return json.loads(invoke("locate", "--grid-bits", str(g), "--q", str(q),
                                     "--p", str(p), *options))
        high = lookup(256, 255, 254, "--cell", "0")
        self.assertEqual(high, json.loads((HERE / "examples/grid256.json").read_text()))
        self.assertEqual(high["query"]["tick"], (1 << 256) + 5)
        self.assertEqual(high["query"]["signed_ulp"], -1)
        for neighbor in (-1, 0, 1):
            x = str(Fraction((1 << 256) + 5 + neighbor, 1 << 256))
            row = lookup(256, 255, 254, "--x", x)
            self.assertEqual(row["inside_interval"], neighbor == 0)
        last = lookup(256, 255, 254, "--cell", str((1 << 253) - 1))
        self.assertEqual(last["query"]["via"], "2")
        self.assertEqual(last["query"]["signed_ulp"], 1)
        close = lookup(12, 12, 11, "--cell", "0", "--via", "odd")
        self.assertEqual(close["query"]["signed_ulp"], -1)
        exact = lookup(12, 13, 11, "--cell", "0", "--via", "odd")
        self.assertIsNone(exact["interval"])
        self.assertEqual(exact["query"]["x"], exact["midpoint"])
        non64 = lookup(256, 24, 11, "--cell", "0")
        self.assertIsNone(non64["query"]["ieee_hex"]["source_binary64"])
        for args in (["--cell", "-1"], ["--cell", "4"], ["--x", "2"],
                     ["--cell", "0", "--x", "1"]):
            self.assertIn("error:", invoke("locate", *args, ok=False))

    def test_matrix_and_exact_raw_failure_sets(self):
        for option, file in (("--check", "matrix"), ("--runs", "failure-runs")):
            self.assertEqual(invoke("matrix", option), (HERE / f"evidence/{file}.csv").read_text())
        by_combo = defaultdict(dict)
        for row in rows("evidence/failure-runs.csv"):
            key = row["p"], row["q"], row["mode"]
            for tick in range(int(row["first_tick"]), int(row["last_tick"]) + 1):
                self.assertNotIn(tick, by_combo[key])
                by_combo[key][tick] = int(row["signed_ulp"])
        matrix = rows("evidence/matrix.csv")
        self.assertEqual(len(matrix), 70)
        for row in matrix:
            p, q, mode = row["p"], row["q"], row["mode"]
            fails = by_combo[(p, q, mode)]
            self.assertEqual(int(row["count"]), len(fails))
            self.assertEqual(Fraction(row["rate"]), Fraction(len(fails), 16384))
            self.assertEqual(int(row["max_abs_ulp"]), max(map(abs, fails.values()), default=0))
            self.assertEqual(bool(fails), mode == "nearest" or int(q) == int(p) + 1)
            if fails:
                self.assertEqual(int(row["least_tick"]), min(fails))
                shortest = min(fails, key=lambda n: (Fraction(n, 16384).denominator, n))
                self.assertEqual(int(row["shortest_tick"]), shortest)
                self.assertEqual(max(map(abs, fails.values())), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
