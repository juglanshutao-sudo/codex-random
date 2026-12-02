import csv
import gzip
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "replicate_table.py"
WEIGHTS = ["PWGTP", *[f"PWGTP{i}" for i in range(1, 81)]]


class ReplicateTableTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.spec = {"title": "Working-age people", "universe": "AGEP >= 18",
                     "target": "SEX == 2", "groups": {"18–59": "AGEP < 60", "60+": "AGEP >= 60"}}
        self.data = self.dir / "people.csv"
        self.rows = [[20, 2, 20, *([30] * 40 + [10] * 40)],
                     [40, 1, 30, *([20] * 40 + [50] * 40)],
                     [63, 2, 12, *([13] * 79 + [-1])],
                     [10, 1, 80, *([80] * 80)]]
        self.write_data(["AGEP", "SEX", *WEIGHTS], self.rows)

    def write_data(self, headers, rows):
        with self.data.open("w", newline="") as stream:
            w = csv.writer(stream)
            w.writerow(headers)
            w.writerows(rows)

    def invoke(self, path=None, spec=None, *args):
        definition = self.dir / "spec.json"
        definition.write_text(json.dumps(spec if spec is not None else self.spec))
        return subprocess.run([sys.executable, str(PROGRAM), str(path or self.data),
                               "--definition", str(definition), *args], capture_output=True, text=True)

    def table(self, path=None, spec=None):
        p = self.invoke(path, spec)
        self.assertEqual(p.returncode, 0, p.stderr)
        return list(csv.DictReader(io.StringIO(p.stdout)))

    def test_recomputed_ratio_and_subgroup_additivity(self):
        total, younger, older = self.table()
        self.assertEqual([r["group"] for r in [total, younger, older]], ["All", "18–59", "60+"])
        self.assertEqual([int(total[k]) for k in ["sample_universe", "sample_target", "base", "count"]], [3, 2, 62, 32])
        self.assertEqual(int(total["count"]), int(younger["count"]) + int(older["count"]))
        self.assertEqual(float(younger["percent"]), 40)
        # First half yield 30/50, second 10/60. Holding the base fixed gives the wrong SE.
        se = math.sqrt(2 * ((60 - 40)**2 + (100/6 - 40)**2))
        self.assertAlmostEqual(float(younger["percent_se"]), se)
        self.assertAlmostEqual(float(younger["percent_moe90"]), se * 1.645)
        self.assertAlmostEqual(float(older["count_se"]), math.sqrt((79 + 13**2) / 20))
        self.assertEqual(older["negative_replicate_bases"], "1")

    def test_zero_replicate_preserves_full_point_and_count_uncertainty(self):
        self.rows[0][3] = -20
        self.write_data(["AGEP", "SEX", *WEIGHTS], self.rows)
        row = self.table()[1]
        self.assertEqual(float(row["percent"]), 40)
        self.assertEqual(row["percent_se"], "")
        self.assertIn("1", row["zero_replicate_bases"])
        self.assertIn("zero_replicate_base", row["percent_status"])
        self.assertGreater(float(row["count_se"]), 0)

    def test_zero_target_distinct_from_empty_base(self):
        self.spec["target"] = "SEX == 3"
        self.spec["groups"]["95+"] = "AGEP >= 95"
        self.spec["groups"]["60+"] = "60 <= AGEP < 95"
        total, _, _, empty = self.table()
        self.assertEqual(float(total["percent"]), 0)
        self.assertEqual(total["count_status"], "zero_estimate_use_gvf")
        self.assertEqual(total["count_se"], "")
        self.assertEqual(empty["percent"], "")
        self.assertEqual(empty["percent_status"], "zero_full_base")

    def test_invalid_schema_and_overlap_fail_before_publishing(self):
        self.spec["groups"]["Overlap"] = "AGEP == 63"
        output = self.dir / "result"
        p = self.invoke(None, None, "--out", str(output))
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("overlap", p.stderr)
        self.assertFalse(output.exists())
        self.write_data(["AGEP", "SEX", *WEIGHTS[:-1]], [])
        self.assertIn("PWGTP80", self.invoke().stderr)

    def test_person_only_and_blank_numeric_fields(self):
        self.write_data(["RT","AGEP","SEX",*WEIGHTS], [["H", *self.rows[0]]])
        self.assertIn("RT", self.invoke().stderr)
        self.write_data(["AGEP","SEX",*WEIGHTS], [["",*self.rows[0][1:]]])
        rows = self.table(spec={"title":"Blank age", "universe":"missing(AGEP)", "target":"AGEP != 10"})
        self.assertEqual((rows[0]["sample_universe"],rows[0]["sample_target"]), ("1","0"))

    def test_zip_and_gzip_match_and_export_is_reopenable(self):
        zipped = self.dir / "people.zip"
        with zipfile.ZipFile(zipped,"w") as archive:
            archive.write(self.data, "psam_p11.csv")
            archive.writestr("README.txt", "metadata")
        gz = self.dir / "people.csv.gz"
        gz.write_bytes(gzip.compress(self.data.read_bytes()))
        self.assertEqual(self.table(zipped), self.table(gz))
        out = self.dir / "result"
        p = self.invoke(zipped, None, "--out", str(out))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads((out/"definition.json").read_text()), self.spec)
        self.assertEqual(len((out/"replicates.csv").read_text().splitlines()), 1 + 3 * 81)
        self.assertEqual(json.loads((out/"summary.json").read_text())["input_rows"],4)
        p = self.invoke(zipped, None, "--out", str(out))
        self.assertNotEqual(p.returncode, 0)

    def test_uncovered_people_invalid_expressions_and_full_weights_report_diagnostics(self):
        self.spec["groups"].pop("60+")
        self.assertIn("uncovered", self.invoke().stderr)
        self.spec["target"] = "sum(SEX)"
        self.assertIn("comparisons", self.invoke().stderr)
        self.spec["target"] = "OTHER == 1"
        self.assertIn("OTHER", self.invoke().stderr)
        self.spec["target"] = "True"
        self.rows[0][2] = 0
        self.write_data(["AGEP", "SEX", *WEIGHTS], self.rows)
        self.assertIn("PWGTP must be", self.invoke().stderr)

    def test_multi_csv_archive_requires_explicit_member(self):
        zipped = self.dir / "two.zip"
        with zipfile.ZipFile(zipped, "w") as z:
            z.write(self.data, "people.csv")
            z.writestr("other.csv", "other")
        self.assertIn("--member", self.invoke(zipped).stderr)
        p = self.invoke(zipped, None, "--member", "people.csv")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout, self.invoke().stdout)

    def test_published_examples_replay(self):
        for data, analysis, bundle in [
            ("dc_person.csv.gz", "dc_women_by_age.json", "dc_result"),
            ("wy_age85plus_public_person.csv", "wy_85plus_by_sex.json", "wy_result"),
        ]:
            with self.subTest(input=data):
                examples = ROOT / "examples"
                p = subprocess.run([sys.executable, str(PROGRAM), str(examples/"data"/data),
                                    "--definition", str(examples/analysis), "--out", str(self.dir/bundle)],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stderr)
                for name in ["definition.json", "summary.json", "table.csv", "replicates.csv"]:
                    self.assertEqual((self.dir/bundle/name).read_bytes(), (examples/bundle/name).read_bytes())

    def test_official_dc_and_wy_benchmarks(self):
        data = ROOT / "examples/data"
        for state, file in [("11", "dc_person.csv.gz"), ("56", "wy_age85plus_public_person.csv")]:
            with (data/"official.csv").open() as stream:
                refs = {r["CHARACTERISTIC"]: r for r in csv.DictReader(stream) if r["STATE"] == state}
            cases = [("Total population","True"), ("Total males (SEX=1)","SEX == 1"), ("Age 0-4","AGEP <= 4")] if state == "11" else [("Age 85 and over","True")]
            for label,target in cases:
                with self.subTest(state=state,label=label):
                    row = self.table(data/file, {"title":label,"universe":"True","target":target})[0]
                    ref = refs[label]
                    self.assertEqual(int(row["count"]), int(ref["PUMS_EST_23"]))
                    if int(ref["PUMS_SE_23"]):
                        self.assertEqual(round(float(row["count_se"])),int(ref["PUMS_SE_23"]))
                        self.assertEqual(round(float(row["count_moe90"])),int(ref["PUMS_MOE_23"]))
                    else:
                        self.assertIn("zero_sdr", row["count_status"])
                        self.assertEqual(row["count_moe90"], "")


if __name__ == "__main__":
    unittest.main()
