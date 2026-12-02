import csv
from dataclasses import replace
from fractions import Fraction as F
import io
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from yarn_grade import Job, PlanError, chart, parse, solve

BASE = Path(__file__).resolve().parent
SAMPLE = BASE / "examples" / "so-simple-xs.json"


def design_file(name):
    return json.loads((BASE / "examples" / name).read_text())


class Conversion(unittest.TestCase):
    def test_published_dimensions(self):
        j = parse(design_file(SAMPLE.name))
        self.assertEqual((j.start, j.end, j.height), (20, F("40.8"), F(350, 9)))
        p = solve(j)
        self.assertEqual((p["start_stitches"], p["end_stitches"], p["rows"]), (46, 90, 116))
        self.assertEqual(len(p["events"]), 22)
        self.assertEqual(p["dimensions"]["height"]["error"], "-2/9")

    def test_mixed_units_with_reverse_shaping(self):
        j = parse(design_file("taper.json"))
        self.assertEqual(j.stitch_density, F("5.334"))
        p = solve(j)
        rows = list(csv.DictReader(io.StringIO(chart(j, p))))
        self.assertEqual(len(rows), 36)
        self.assertEqual(rows[0]["side"], "WS")
        self.assertEqual([n + 1 for n, r in enumerate(rows) if int(r["delta"])],
                         [8, 12, 16, 22, 26, 30])
        self.assertEqual(sum(int(r["delta"]) for r in rows), -12)
        self.assertEqual(rows[-1]["stitches_after"], "38")

    def test_exact_inch_centimetre(self):
        raw = design_file(SAMPLE.name)
        raw["unit"] = "in"
        raw["rules"].update(width_tolerance="0.393701", height_tolerance="0.196851")
        p = solve(parse(raw))
        self.assertEqual((p["start_stitches"], p["end_stitches"], p["rows"]), (46, 90, 116))
        self.assertEqual(F(p["dimensions"]["end_width"]["actual"]) * F("2.54"), 40)

    def test_rounding_counterexample_and_flat_piece(self):
        j = Job("probe", "cm", F("11.1"), F("14.2"), F(6), F(1), F(1), 3, 2, 1,
                "RS", "RS", 0, 0, F(3), F(0))
        p = solve(j)
        self.assertEqual((p["start_stitches"], p["end_stitches"]), (11, 17))
        self.assertEqual([e["row"] for e in p["events"]], [1, 3, 5])
        with self.assertRaisesRegex(PlanError, "reachable"):
            solve(replace(j, width_tol=F(1)))
        self.assertFalse(solve(replace(j, end=j.start, before=6))["events"])

    def test_validation_and_error_recovery(self):
        for key, value in (("plain_before", -1), ("row_repeat", 0), ("stitch_repeat", True),
                           ("shape_on", "left"), ("first_side", ["RS"]), ("width_tolerance", "NaN")):
            raw = design_file(SAMPLE.name)
            raw["rules"][key] = value
            with self.subTest(key=key), self.assertRaises(PlanError):
                parse(raw)
        raw = design_file(SAMPLE.name)
        raw["swatch"]["width"] = 0
        with self.assertRaisesRegex(PlanError, "greater than zero"):
            parse(raw)
        raw["swatch"]["width"] = 10
        self.assertEqual(solve(parse(raw))["end_stitches"], 90)

    def test_brute_force_oracle(self):
        rng = random.Random(41)
        for _ in range(400):
            a, b = (F(rng.randint(8, 26), 2) for _ in range(2))
            j = Job("oracle", "cm", a, b, F(rng.randint(5, 20), 2), F(1), F(1),
                    rng.randint(1, 4), rng.randint(0, 2), rng.randint(1, 3),
                    rng.choice(("RS", "WS")), rng.choice(("RS", "WS", "either")),
                    rng.randrange(3), rng.randrange(3), F(rng.randint(1, 4)), F(rng.randint(0, 3)))
            def widths(w):
                return [v for v in range(1, 19) if abs(w - v) <= j.width_tol
                        and v - j.edges >= max(j.repeat, 2 if a != b else 1)
                        and (v - j.edges) % j.repeat == 0]
            candidates = []
            for x, y, n in product(widths(a), widths(b), range(1, 15)):
                if (x < y, x > y) != (a < b, a > b) or (x - y) % 2:
                    continue
                if n % j.row_repeat or abs(n - j.height) > j.height_tol or n < j.before + j.after:
                    continue
                valid = [row for row in range(j.before + 1, n - j.after + 1)
                         if j.shape_on == "either" or (row % 2 == 1) == (j.first_side == j.shape_on)]
                if len(valid) >= abs(x - y) // 2:
                    ea, eb = abs(x - a), abs(y - b)
                    candidates.append((ea + eb, max(ea, eb), abs(n - j.height), x, y, n))
            if not candidates:
                with self.assertRaises(PlanError):
                    solve(j)
                continue
            p = solve(j)
            self.assertEqual((p["start_stitches"], p["end_stitches"], p["rows"]), min(candidates)[3:])
            rows = [e["row"] for e in p["events"]]
            self.assertEqual(rows, sorted(set(rows)))
            for row in rows:
                self.assertTrue(j.before < row <= p["rows"] - j.after)
                self.assertTrue(j.shape_on == "either" or (row % 2 == 1) == (j.first_side == j.shape_on))

    def test_cli_save_reopen_corruption_overwrite(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-B", str(BASE / "yarn_grade.py"), *args],
                                  capture_output=True, text=True, cwd=directory)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "saved.json"
            first = cli("plan", str(SAMPLE))
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(cli("plan", str(SAMPLE), "--format", "json", "-o", str(path)).returncode, 0)
            self.assertEqual(cli("open", str(path)).stdout, first.stdout)
            self.assertNotEqual(cli("plan", str(SAMPLE), "-o", str(path)).returncode, 0)
            self.assertNotEqual(cli("open", str(path), "-o", str(path), "--force").returncode, 0)
            data = json.loads(path.read_text())
            data["result"]["events"][0]["row"] += 1
            path.write_text(json.dumps(data))
            bad = cli("open", str(path))
            self.assertEqual(bad.returncode, 2)
            self.assertIn("does not match", bad.stderr)
            path.write_text('{"x":1,"x":2}')
            self.assertIn("duplicate", cli("plan", str(path)).stderr)
            path.write_text("not JSON")
            self.assertEqual(cli("plan", str(path)).returncode, 2)
            self.assertEqual(cli("plan", str(SAMPLE), "--format", "csv", "-o", str(path), "--force").returncode, 0)
            self.assertEqual(len(path.read_text().splitlines()), 117)


if __name__ == "__main__":
    unittest.main()
