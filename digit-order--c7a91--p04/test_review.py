import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from study import ROOT, load_errors, report


class ReviewTests(unittest.TestCase):
    def test_row_width_and_numbers(self):
        raw = (ROOT / "evidence/main/trials.csv").read_text().splitlines()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "input.csv"
            for bad in (raw[1]+",orphan", raw[1]+",", raw[1].rsplit(",",1)[0],
                        raw[1].rsplit(",",1)[0]+",bad"):
                path.write_text("\n".join([raw[0], bad])+"\n")
                with self.subTest(row=bad), self.assertRaisesRegex(ValueError, "row 2"):
                    load_errors(path)

    def test_cli_bad_row_has_no_output(self):
        raw = (ROOT / "evidence/main/trials.csv").read_text().splitlines()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path/"bad.csv").write_text("\n".join([raw[0], raw[1]+","])+"\n")
            result = subprocess.run(
                [sys.executable, str(ROOT/"study.py"), "report", "--raw", str(path/"bad.csv"),
                 "--out", str(path/"out")], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("row 2", result.stderr)
            self.assertFalse((path/"out").exists())

    def test_source_binding_and_overwrite(self):
        source = ROOT / "evidence/main/trials.csv"
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            base = tmp / "base"
            changed = tmp / "changed.csv"
            with source.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            for row in rows:
                if row["case"] == "product" and row["m"] == "10":
                    row["early"] = str(2*float(row["early"]))
            with changed.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            report(source,base)
            before = {p.name:p.read_bytes() for p in base.iterdir()}
            with self.assertRaisesRegex(ValueError, "empty"):
                report(changed,base)
            self.assertEqual(before, {p.name:p.read_bytes() for p in base.iterdir()})
            out = tmp/"new"
            report(changed,out)
            self.assertEqual((out/"trials.csv").read_bytes(),changed.read_bytes())
            metadata = json.loads((out/"manifest.json").read_text())
            digest = hashlib.sha256(changed.read_bytes()).hexdigest()
            self.assertEqual(metadata["raw_sha256"],digest)
            self.assertEqual(metadata["kind"], "reanalysis")
            self.assertIn(digest, (out/"report.md").read_text())
            for name, value in metadata["derived_sha256"].items():
                self.assertEqual(value,hashlib.sha256((out/name).read_bytes()).hexdigest())
            ratio = lambda p: json.loads((p/"primary.json").read_text())["reverse"]["ratio"]
            self.assertAlmostEqual(ratio(out),2*ratio(base))


class DimensionTests(unittest.TestCase):
    def test_anova_variance_against_exhaustive_small_product(self):
        import itertools
        import numpy as np
        from quadrature import variance_profile
        w = np.array([.8,.5,.2,.1])
        b = w**2/3
        expected = np.array([sum(np.prod(terms) for terms in itertools.combinations(b,k))
                             for k in range(1,len(w)+1)])
        calc = variance_profile(w)
        np.testing.assert_allclose(calc["by_order"],expected/expected.sum())
        self.assertAlmostEqual(calc["variance"],expected.sum())

    def test_dimension_thresholds_and_permutations(self):
        import numpy as np
        from permutation_study import assignments
        from quadrature import WEIGHTS, variance_profile
        base = variance_profile(WEIGHTS)
        self.assertEqual(base["truncation"],12)
        self.assertEqual(variance_profile(WEIGHTS[::-1])["truncation"],32)
        self.assertAlmostEqual(base["prefix"][3],.76714913)
        for indices in assignments().values():
            self.assertEqual(sorted(indices),list(range(len(WEIGHTS))))
            profile = variance_profile(WEIGHTS[indices])
            self.assertAlmostEqual(profile["variance"],np.prod(1+WEIGHTS**2/3)-1)
            np.testing.assert_allclose(base["by_order"],profile["by_order"])
            self.assertEqual(profile["superposition"],3)
