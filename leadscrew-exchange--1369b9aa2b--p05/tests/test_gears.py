import csv
from fractions import Fraction as F
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import gears


class GearTests(unittest.TestCase):
    def setUp(self):
        self.job = gears.read(ROOT / "examples/grizzly-13.json")

    def test_manufacturer_table(self):
        order = gears.build(self.job, "all", 20, 1)
        row = next(r for r in order["rows"] if r["gears"] == [40, 65, 60, 30])
        self.assertEqual((row["ratio"], row["tpi"], row["error_ppm"]), ("16/13", "13", "0"))

    def test_exact_conversion(self):
        data = gears.read(ROOT / "examples/metric-translation.json")
        self.assertEqual(gears.build(data, "all", 2, 1)["rows"][0]["pitch_mm"], "1")

    def test_physical_stock_oracle(self):
        for physical in ([20], [20, 20], [20, 20, 20, 20], [20, 20, 40, 60], [21, 30, 37, 42, 61]):
            with self.subTest(physical=physical):
                stock = {n: physical.count(n) for n in set(physical)}
                expected = {}
                for size in (2, 4):
                    for arr in permutations(physical, size):
                        meshes = sorted(zip(arr[::2], arr[1::2]))
                        key = sum((tuple(pair) for pair in meshes), ())
                        ratio = F(arr[0], arr[1])
                        if size == 4:
                            ratio *= F(arr[2], arr[3])
                        expected[key] = ratio
                actual = list(gears.candidates(stock, "all"))
                self.assertEqual(len(actual), len(dict(actual)))
                self.assertEqual(dict(actual), expected)

    def test_relative_error(self):
        order = gears.build(self.job, "simple", 12, 1)
        self.assertTrue(any(F(row["drift_mm"]) < 0 for row in order["rows"]))
        for row in order["rows"]:
            expected = (F(row["pitch_mm"]) - F(127, 65)) * F(254, 5) / F(127, 65)
            self.assertEqual(F(row["drift_mm"]), expected)

    def test_malformed_inputs(self):
        for target in ("0", "-1", "NaN", "1/0", "1e4000"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                gears.build(dict(self.job, length_mm=target), "all", 8, 1)
        with self.assertRaisesRegex(ValueError, "没有方案"):
            gears.build(dict(self.job, gears=[{"teeth": 65, "count": 1}]), "all", 1, 1)

    def test_actual_cli_and_recovery(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "gears.py"), *map(str, args)],
                                  capture_output=True, text=True)

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "order.json"
            table = Path(directory) / "order.csv"
            sample = ROOT / "examples/grizzly-13.json"
            fail = run("plan", sample, "--limit", "0", "--save", out)
            self.assertEqual(fail.returncode, 2)
            self.assertFalse(out.exists())
            generated = run("plan", sample, "--pick", 2, "--save", out)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            self.assertEqual(run("show", out).stdout, generated.stdout)
            self.assertEqual(run("csv", out, table).returncode, 0)
            with table.open() as stream:
                chosen = next(row for row in csv.DictReader(stream) if row["selected"] == "1")
            self.assertEqual((chosen["driver1"], chosen["driven1"], chosen["tpi"]), ("40", "65", "13"))
            edited = json.loads(out.read_text())
            edited["rows"][0]["ratio"] = "1"
            out.write_text(json.dumps(edited))
            self.assertEqual(run("show", out).returncode, 2)
            self.assertEqual(run("csv", out, table).returncode, 2)
            self.assertTrue(table.read_bytes().endswith(b"\r\n"))


if __name__ == "__main__":
    unittest.main()
