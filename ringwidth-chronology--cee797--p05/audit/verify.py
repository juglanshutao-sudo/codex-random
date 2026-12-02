"""End-to-end checks against the pinned dplR run and constructed boundary cases."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from math import fsum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from chronology import InvalidData, analyze, biweight, parse


def row(name, year, *values):
    return f"{name:<8}{year:4d}" + "".join(" " * 6 if v is None else f"{v:>6}" for v in values)


def rows(*lines):
    return ("\n".join(lines) + "\n").encode("ascii")


def read(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


class Boundaries(unittest.TestCase):
    def test_missing_width_units_gaps_and_real_999(self):
        data = rows(row("X", 1906, 1, 0, None, -88), row("X", 1910, 999, 4, -9999),
                    row("Z", 1906, 3, 999))
        cores, events = parse(data)
        self.assertEqual([(c.name, c.precision) for c in cores], [("X", 1000), ("Z", 100)])
        self.assertEqual(list(cores[0].obs), [1906, 1907, 1910, 1911])
        kinds = {(core, year, kind) for core, year, kind, _, _ in events}
        self.assertIn(("X", 1907, "zero_width"), kinds)
        self.assertIn(("X", 1908, "blank_or_unrecorded"), kinds)
        self.assertIn(("X", 1909, "negative_missing"), kinds)
        a = analyze(cores, events)["annual"][1]
        self.assertEqual(a[2][1:5], (None, None, 0, 0))
        self.assertEqual(a[1][1:5], (0.0, 0.0, 1, 1))

    def test_partial_decade_and_order(self):
        x = row("A", 1998, 10, 20)
        y = row("A", 2000, 30, 999)
        z = row("B", 1999, 3, 999)
        self.assertEqual(analyze(*parse(rows(x, y, z)))["annual"],
                         analyze(*parse(rows(z, y, x)))["annual"])
        cores, _ = parse(rows("NOAA metadata line", x, y), 1)
        self.assertEqual(cores[0].last, 2000)

    def test_malformed_input(self):
        for text in [rows(row("A", 1900, 4)), rows(row("A", 1900, 3, 999), row("A", 1900, 6, 999)),
                     rows(row("A", 1900, 999, 3, 999)), rows(row("A", 1909, 1, 2, 999)),
                     rows(row("A", 1900, 1, "bad", 999)), b"bad\tline\n", rows(row("A", 1900, 999))]:
            with self.subTest(text=text), self.assertRaises(InvalidData):
                parse(text)

    def test_zero_baseline(self):
        a = analyze(*parse(rows(row("A", 1900, 0, 0, 999), row("B", 1901, 1, 999))))
        self.assertEqual(a["cores"][1][0][-1], "all_zero")
        self.assertEqual(a["annual"][1][0][3], 0)
        self.assertEqual(a["annual"][1][1][3], 1)

    def test_ties_outlier_and_single(self):
        for values, expected, reason in [([0.1], 0.1, "single"), ([2, 2], 2, "zero_mad_epsilon"),
                                         ([1, 1, 1, 9], 1, "zero_mad_epsilon"), ([0, 2], 1, "biweight")]:
            index, _, _, _, method = biweight(values)
            self.assertAlmostEqual(index, expected)
            self.assertEqual(method, reason)
        self.assertEqual(biweight([1, 1, 1, 9])[3], [1, 1, 1, 0])

    def test_rebuild_pinned_noaa_and_dplr(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            out = Path(tmp) / "new"
            cmd = [sys.executable, str(ROOT / "chronology.py"), "build", str(ROOT / "data/ca533.rwl"), str(out)]
            subprocess.run(cmd, capture_output=True, check=True)
            for file in (ROOT / "demo").iterdir():
                self.assertEqual((out / file.name).read_bytes(), file.read_bytes(), file.name)
            again = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(again.returncode, 2)
            self.assertIn("already exists", again.stderr)
            input_sha = hashlib.sha256((ROOT / "data/ca533.rwl").read_bytes()).hexdigest()
            self.assertEqual(input_sha, "2df48948af003c2fd19d9128de3e8b46490af283ff2adc40ff207c8bf550d11b")
            a, ref = read(out / "annual.csv"), read(ROOT / "evidence/dplr-reference.csv")
            self.assertEqual(len(a), len(ref))
            self.assertEqual(len(a), 1358)
            grouped = defaultdict(list)
            for item in read(out / "weights.csv"):
                grouped[item["year"]].append(item)
            diff = defaultdict(list)
            for local, expected in zip(a, ref):
                self.assertEqual(local["year"], expected["year"])
                self.assertEqual(int(local["depth"]), int(expected["depth"]))
                ledger = grouped[local["year"]]
                self.assertAlmostEqual(fsum(float(l["weight_share"]) for l in ledger), 1.0, places=13)
                self.assertAlmostEqual(fsum(float(l["contribution"]) for l in ledger), float(local["robust_index"]), places=13)
                for column, target in [("arithmetic_index", "arithmetic"), ("robust_index", "robust"),
                                       ("robust_index", "dplr_mean_default")]:
                    diff[target].append(abs(float(local[column])-float(expected[target])))
            maxima = {k:max(v) for k,v in diff.items()}
            self.assertLess(maxima["robust"], 1e-13)
            self.assertLess(maxima["arithmetic"], 1e-13)
            print(json.dumps(dict(years=len(a), max_abs_error=maxima, observations=sum(map(len,grouped.values())))))
            shown = subprocess.check_output([sys.executable, str(ROOT / "chronology.py"), "year", str(out), "1183"], text=True)
            self.assertIn("CAM191", shown)
            self.assertIn("depth=15", shown)


if __name__ == "__main__":
    unittest.main(verbosity=2)
