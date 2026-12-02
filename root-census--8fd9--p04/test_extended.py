import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction as F

from census import isolate
from polynomial import poly
from stress import run


@unittest.skipUnless(importlib.util.find_spec("sympy"), "独立证书复核需要安装 SymPy")
class IndependentCheckerTest(unittest.TestCase):
    def test_archive_and_mutations(self):
        from verify_certificate import load_records, verify_record
        root = Path(__file__).with_name("results")
        for filename, total in [("certificates.jsonl", 101), ("stress-certificates.jsonl", 38)]:
            records = load_records((root / filename).read_text())
            self.assertEqual(sum(verify_record(r) for r in records), total)
        record = {"coeffs_desc": [9, -6, 1], "a": "0", "b": "1", "width": "1/1024",
                  **isolate(poly([1, -6, 9]), F(0), F(1), F(1, 1024))}
        for target, field, replacement in [
                ("record", "roots", []), ("record", "with_multiplicity", -1),
                ("record", "distinct", True), ("record", "radical_desc", ["1", "-1/2"]),
                ("row", "factor_desc", ["1", "-1/2"]), ("row", "vl", 4),
                ("row", "left", "342/1024"), ("row", "right", "170/512"),
                ("row", "multiplicity", 3), ("row", "kind", "point")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                bad = copy.deepcopy(record)
                container = bad if target == "record" else bad["roots"][0]
                container[field] = replacement
                verify_record(bad)


class StressTest(unittest.TestCase):
    def test_predeclared_predictions(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            rows, certs = run(Path(directory))
        self.assertEqual(len(rows), 28)
        by_family = {}
        for row in rows:
            by_family.setdefault(row["family"], []).append(row)
        degree = by_family["degree"]
        self.assertEqual([r["degree"] for r in degree], [3,5,7,9,11])
        self.assertTrue(all(a["horner_steps"] < b["horner_steps"] for a, b in zip(degree, degree[1:])))
        primitive = by_family["primitive"]
        self.assertLess(primitive[0]["chain_bits"], primitive[-1]["chain_bits"])
        self.assertTrue(all(r["content_bits"] == 1 for r in primitive))
        scales = [c for c in certs if c["family"] == "scale"]
        for c in scales:
            for field in ("roots", "radical_desc", "work"):
                self.assertEqual(c[field], scales[0][field])
        gap = by_family["gap"]
        self.assertLess(gap[0]["evaluations"], gap[-1]["evaluations"])
        for row in by_family["width"]:
            k = row["parameter"]
            self.assertEqual(row["horner_steps"], k + 2)
            self.assertEqual(row["evaluations"], 2 * (k + 2))
            self.assertEqual(row["chain_bits"], 2)
        self.assertEqual([r["exact_found"] for r in by_family["perturb"]], [2,1,0])
        self.assertEqual([r["scan_found"] for r in by_family["grid_zero"]], [1,2])
        self.assertEqual(by_family["odd_cluster"][0]["scan_found"], 1)
