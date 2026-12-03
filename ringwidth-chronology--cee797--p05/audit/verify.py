"""End-to-end checks against the pinned dplR run and constructed boundary cases."""
import csv
import hashlib
import gzip
import io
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
from chronology import InvalidData, analyze, biweight, leave_one_out, parse
from review_cases import run as review_cases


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

    def test_review_boundary_cli(self):
        results = review_cases()
        for name, length in [("leading-one", 1), ("leading-two", 2)]:
            output = results[name]
            self.assertEqual(output["exit"], 0)
            self.assertEqual(output["cores"][0]["first_year"], "1900")
            self.assertEqual(len(output["annual"]), length + 1)
            for i in range(length):
                annual = output["annual"][i]
                self.assertEqual((annual["year"], annual["depth"], annual["robust_index"]),
                                 (str(1900+i), "0", ""))
                self.assertIn({"core":"A", "year":str(1900+i), "event":"blank_or_unrecorded",
                               "source_line":"1", "raw_field":""}, output["events"])
            self.assertEqual(output["annual"][-1]["robust_index"], "1.0")
        for name in ["fine-999-over-decade", "late-terminator"]:
            self.assertEqual(results[name]["exit"], 2)
            self.assertFalse(results[name]["output_created"])
        for name in ["adjacent-terminator", "fine-999-in-decade"]:
            self.assertEqual(results[name]["exit"], 0)
        self.assertAlmostEqual(float(results["fine-999-in-decade"]["cores"][0]["baseline_mm"]), 0.5035)

    def test_declared_blank_series(self):
        data = rows(row("X", 1900, None, None, -9999), row("Y", 1901, 5, 999))
        tables = analyze(*parse(data))
        self.assertEqual(tables["cores"][1][0][-1], "no_widths")
        self.assertEqual(tables["annual"][1][0][1:5], (None, None, 0, 0))
        data = rows(row("X", 1909, None), row("X", 1910, 18, 999))
        self.assertEqual(parse(data)[0][0].first, 1909)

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

    def test_second_site_noaa_tabular_and_dplr(self):
        raw = (ROOT / "data/ca635.rwl").read_bytes()
        table = (ROOT / "data/ca635-noaa.rwl").read_bytes()
        metadata = json.loads((ROOT / "data/ca635-metadata.json").read_text())
        for name, data in [("ca635.rwl", raw), ("ca635-noaa.rwl", table)]:
            self.assertEqual(hashlib.sha256(data).hexdigest(), metadata[name]["sha256"])
        rows = csv.DictReader((line for line in table.decode("ascii").splitlines()
                               if line.strip() and not line.startswith("#")), delimiter="\t")
        template = {}
        for record in rows:
            for col, value in record.items():
                if col.endswith("_raw") and value.strip() not in ("", "NaN"):
                    template[(col[:-4], int(record["age_CE"]))] = int(value)
        cores, events = parse(raw, 3)
        self.assertEqual(len(cores), 22)
        self.assertEqual({c.precision for c in cores}, {1000})
        decoded = {(c.name, y):o.raw for c in cores for y,o in c.obs.items()}
        self.assertEqual(len(decoded), 1614)
        self.assertEqual(decoded, template)
        annual = analyze(cores, events)["annual"][1]
        ref = read(ROOT / "evidence/ca635-reference.csv")
        self.assertEqual(len(annual), len(ref))
        self.assertEqual(len(ref), 108)
        for (year, robust, arithmetic, depth, *_), expected in zip(annual, ref):
            self.assertEqual((year, depth), (int(expected["year"]), int(expected["depth"])))
            self.assertAlmostEqual(robust, float(expected["robust"]), places=13)
            self.assertAlmostEqual(arithmetic, float(expected["arithmetic"]), places=13)

    def test_influence_against_dplr_on_every_single_omission(self):
        references = {}
        with gzip.open(ROOT / "evidence/dplr-influence-reference.csv.gz", "rt", newline="") as f:
            for row in csv.DictReader(f):
                references[(row["site"], int(row["year"]), row["core"])] = row
        max_error = 0.0
        undefined = 0
        self.assertEqual(len(references), 24890)
        for site, header in [("ca533", 0), ("ca635", 3)]:
            annual_groups = defaultdict(list)
            tables = analyze(*parse((ROOT / f"data/{site}.rwl").read_bytes(), header))
            for year, core, _, _, _, index, *_ in tables["weights"][1]:
                annual_groups[year].append((core, index))
            for year, records in annual_groups.items():
                names, values = zip(*records)
                for core, full, without, delta, method in leave_one_out(names, values):
                    ref = references.pop((site, year, core))
                    self.assertEqual(int(ref["remaining_depth"]), len(records) - 1)
                    if ref["without"] == "":
                        self.assertEqual((without, delta, method), (None, None, "empty"))
                        undefined += 1
                    else:
                        max_error = max(max_error, abs(without - float(ref["without"])))
                        self.assertAlmostEqual(delta, without - full, places=14)
        self.assertFalse(references)
        self.assertLess(max_error, 1e-13)
        print(json.dumps(dict(omissions=24890, no_remaining_core=undefined, max_refit_error=max_error)))

    def test_sensitivity_entry_point(self):
        def invoke(year):
            return subprocess.check_output([sys.executable, str(ROOT / "chronology.py"), "influence",
                                            str(ROOT / "demo"), str(year), "--csv"], text=True)
        results = list(csv.DictReader(io.StringIO(invoke(1183))))
        magnitudes = [abs(float(r["delta_without_minus_full"])) for r in results]
        self.assertEqual(magnitudes, sorted(magnitudes, reverse=True))
        self.assertEqual(results[0]["core"], "CAM082")
        outlier = next(r for r in results if r["core"] == "CAM191")
        self.assertAlmostEqual(float(outlier["delta_without_minus_full"]), -0.022258, places=6)
        solo = list(csv.DictReader(io.StringIO(invoke(626))))
        self.assertEqual(len(solo), 1)
        self.assertEqual((solo[0]["without_index"], solo[0]["remaining_depth"]), ("", "0"))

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
