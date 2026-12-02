import json
import math
import operator
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import pyarrow as pa
import pyarrow.parquet as pq

from sieve import explain

ROOT = Path(__file__).resolve().parents[1]


class PruningTests(unittest.TestCase):
    def test_three_layouts(self):
        for name, expected in [("sorted", 6), ("shuffled", 0), ("no-statistics", 0)]:
            with self.subTest(name=name):
                report = explain(ROOT / f"examples/{name}.parquet",
                                 [["meter", "ge", "120"], ["meter", "lt", "135"]], True)
                self.assertEqual(report["summary"]["skipped_groups"], expected)
                self.assertEqual(report["summary"]["matching_rows"], 15)
                self.assertEqual(report["summary"]["wrongly_skipped_rows"], 0)

    def test_seeded_groups(self):
        rng = random.Random(6190)
        rows = [rng.choice([i // 9, None]) for i in range(132)]
        rows[:9] = [None] * 9
        floats = [None if x is None else float(x) for x in rows]
        floats[16], floats[17] = 1.0, float("nan")
        ops = {"eq": operator.eq, "ne": operator.ne, "lt": operator.lt,
               "le": operator.le, "gt": operator.gt, "ge": operator.ge}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "mixed.parquet"
            for stats in [True, False]:
                pq.write_table(pa.table({"integer": rows, "float": floats}), path,
                               row_group_size=9, write_statistics=stats)
                for column, values in [("integer", rows), ("float", floats)]:
                    for op, compare in ops.items():
                        for value in [-1, 1, 7, 25]:
                            report = explain(path, [[column, op, str(value)]], True)
                            for g in report["row_groups"]:
                                start = g["group"] * 9
                                expected = sum(compare(x, value) for x in values[start:start+9]
                                               if x is not None)
                                self.assertEqual(g["matching_rows"], expected)
                                if expected:
                                    self.assertEqual(g["decision"], "keep")
                for op, expected in [("is-null", sum(x is None for x in floats)),
                                     ("not-null", sum(x is not None for x in floats)),
                                     ("is-nan", sum(x is not None and math.isnan(x) for x in floats))]:
                    result = explain(path, [["float", op]], True)["summary"]
                    self.assertEqual(result["matching_rows"], expected)
                    self.assertEqual(result["wrongly_skipped_rows"], 0)

    def test_types_and_literals(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "types.parquet"
            day = pa.array(["2024-02-29", "2024-03-01"]).cast(pa.date32())
            dec = pa.array(["7.05", "7.50"]).cast(pa.decimal128(5, 2))
            t = pa.timestamp("ns", tz="UTC")
            pq.write_table(pa.table({"u": pa.array([2**64-1, 0], pa.uint64()),
                                     "time": pa.array([1, 2], t), "day": day, "cost": dec,
                                     "word": ["東京", "å"], "active": [False, True]}),
                           path, row_group_size=1)
            cases = [("u", "eq", str(2**64-1)), ("time", "eq", "1970-01-01T01:00:00.000000001+01:00"),
                     ("day", "lt", "2024-03-01"), ("cost", "le", "7.05"), ("word", "gt", "ö"),
                     ("active", "eq", "false")]
            for case in cases:
                with self.subTest(case=case):
                    s = explain(path, [case], True)["summary"]
                    self.assertEqual((s["skipped_groups"], s["matching_rows"], s["wrongly_skipped_rows"]),
                                     (1, 1, 0))
            for invalid in [("u", "eq", "-1"), ("cost", "eq", "7.501"), ("day", "eq", "2023-02-29"),
                            ("active", "is-nan"), ("missing", "is-null")]:
                with self.assertRaises(ValueError):
                    explain(path, [invalid], False)

    def test_cli_option_shaped_literals(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "dash.parquet"
            pq.write_table(pa.table({"f": [-11., -5., 4.], "s": ["--missing", "ok", "--json"]}), path)
            for tokens, expected in [(["f", "gt", "-1e1"], 2),
                                     (["s", "eq", "--missing"], 1), (["s", "eq", "--json"], 1)]:
                result = subprocess.run([sys.executable, str(ROOT / "sieve.py"), str(path),
                                         "--where", *tokens, "--verify", "--json"],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["summary"]["matching_rows"], expected)

    def test_cli_report_and_errors(self):
        command = [sys.executable, str(ROOT / "sieve.py"), str(ROOT / "examples/sorted.parquet")]
        result = subprocess.run(command + ["--where", "reading", "is-null", "--json"],
                                capture_output=True, text=True, check=True)
        report = json.loads(result.stdout)
        self.assertFalse(report["verified"])
        self.assertNotIn("matching_rows", report["row_groups"][0])
        result = subprocess.run(command + ["--where", "reading", "eq", "nan"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("must be finite", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
