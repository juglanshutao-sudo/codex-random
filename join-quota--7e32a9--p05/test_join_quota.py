import csv
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from join_quota import audit, scan

SCRIPT = Path(__file__).with_name("join_quota.py")


class JoinQuotaTests(unittest.TestCase):
    def write_csv(self, path, header, rows):
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(header)
            writer.writerows(rows)

    def test_sqlite_oracle(self):
        rng = random.Random(711)
        conditions = {
            "inner": "JOIN", "left": "LEFT JOIN",
            "right": "RIGHT JOIN", "full": "FULL OUTER JOIN",
        }
        for case in range(64):
            rows = [
                [tuple(rng.choice(["", "a, b", "A", "a", "01", "1", "中", "x\ny"])
                       for _ in range(2)) for _ in range(rng.randrange(40))]
                for _ in range(2)
            ]
            with tempfile.TemporaryDirectory() as tmp:
                left, right = Path(tmp) / "l.csv", Path(tmp) / "r.csv"
                self.write_csv(left, ("account", "region"), rows[0])
                self.write_csv(right, ("market", "user"), [x[::-1] for x in rows[1]])
                with sqlite3.connect(":memory:") as db:
                    db.execute("CREATE TABLE l (a TEXT,b TEXT)")
                    db.execute("CREATE TABLE r (a TEXT,b TEXT)")
                    for nulls in ("never", "equal"):
                        db.executescript("DELETE FROM l; DELETE FROM r;")
                        for table, entries in zip(("l", "r"), rows):
                            inserts = entries if nulls == "equal" else [
                                tuple(x or None for x in row) for row in entries
                            ]
                            db.executemany(f"INSERT INTO {table} VALUES (?,?)", inserts)
                        first = scan(left, ["account", "region"], nulls, "exact")
                        second = scan(right, ["user", "market"], nulls, "exact")
                        result = audit(first, second, 3, "full")
                        expected = {kind: db.execute(
                            f"SELECT COUNT(*) FROM l {op} r ON l.a=r.a AND l.b=r.b"
                        ).fetchone()[0] for kind, op in conditions.items()}
                        self.assertEqual(result["row_counts"], expected, (case, nulls))

    def test_witness_limits_normalization_and_cli_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.csv", Path(tmp) / "b.csv"
            self.write_csv(a, ["key"], [(" Straße ",), ("STRASSE",), ("solo",)])
            self.write_csv(b, ["key"], [("strasse",)] * 3)
            base = [sys.executable, str(SCRIPT), str(a), str(b), "--key", "key",
                    "--normalize", "strip-casefold", "--join", "left", "--json"]
            for maximum, expected_exit in [(7, 0), (6, 2)]:
                run = subprocess.run(base + ["--max-rows", str(maximum)], capture_output=True, text=True)
                self.assertEqual(run.returncode, expected_exit, run.stderr)
                result = json.loads(run.stdout)
                self.assertEqual(result["row_counts"]["left"], 7)
                self.assertEqual(result["witnesses"][0], {
                    "key": ["strasse"], "left": 2, "right": 3,
                    "output_rows": 6, "extra_rows_vs_larger_group": 3,
                })
            b.write_text("key,key\na,b\n")
            run = subprocess.run(base, capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("duplicate header", run.stderr)

    def test_witness_csv_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.csv", Path(tmp) / "b.csv"
            self.write_csv(a, ["k", "note"], [("x", "multi\nline"), ("solo", "v"),
                                               ("X ", "v"), ("x", "v")])
            self.write_csv(b, ["k"], [("x",)] * 3)
            run = subprocess.run([sys.executable, str(SCRIPT), str(a), str(b), "--key", "k",
                                  "--normalize", "strip-casefold", "--json",
                                  "--witness-lines", "2"], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            witness = json.loads(run.stdout)["witnesses"][0]
            self.assertEqual(witness["left_csv_lines"], [2, 5])
            self.assertEqual(witness["right_csv_lines"], [2, 3])

    def test_explicit_key_pair_and_large_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.csv", Path(tmp) / "b.csv"
            self.write_csv(a, ["literal=key", "region", "payload"], [("7", "N", "a" * 131073)])
            self.write_csv(b, ["a=b", "territory"], [("7", "N"), ("7", "S")])
            command = [sys.executable, str(SCRIPT), str(a), str(b), "--key-pair",
                       "literal=key", "a=b", "--key", "region=territory", "--json"]
            rejected = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(rejected.returncode, 1)
            self.assertIn("field larger", rejected.stderr)
            run = subprocess.run(command + ["--field-size-limit", "150000"],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            report = json.loads(run.stdout)
            self.assertEqual(report["row_counts"]["inner"], 1)
            self.assertEqual(report["key_pairs"], [["literal=key", "a=b"], ["region", "territory"]])

    def test_bad_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            for contents, reason in [
                ("", "missing header"), ("a,b\n1\n", "expected 2 fields"),
                ('a,b\n1,"bad\n', "unexpected end of data"), ("b\nx\n", "missing key"),
            ]:
                path.write_text(contents)
                with self.assertRaisesRegex(ValueError, reason):
                    scan(path, ["a"], "never", "exact")


if __name__ == "__main__":
    unittest.main()
