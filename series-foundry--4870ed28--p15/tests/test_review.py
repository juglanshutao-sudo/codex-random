import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import series

ROOT = Path(__file__).resolve().parents[1]


class ReviewRegressions(unittest.TestCase):
    def test_duplicate_case_and_certificate_keys(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            for name, raw, args in (
                ("case.json", '{"operation":"revert","f":{"precision":3,"precision":2,"coefficients":[0,1]}}', ["run"]),
                ("cert.json", (ROOT / "evidence/catalan-certificate.json").read_text().replace(
                    '"known": "0"', '"known": "999", "known": "0"', 1), ["verify", str(ROOT / "examples/catalan.json")]),
            ):
                path = Path(folder, name)
                path.write_text(raw)
                result = subprocess.run([sys.executable, str(ROOT / "series.py"), *args, str(path)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("duplicate", result.stderr)

    def test_reciprocal_verifier(self):
        for n in (1, 3, 6):
            case = {"operation": "reciprocal", "precision": n,
                    "f": {"precision": 6, "coefficients": ["2/3", "-1/5"]}}
            cert = series.solve(case)
            series.verify(case, cert)
            for key in ("coefficients", "f_times_g"):
                altered = json.loads(json.dumps(cert))
                altered[key][-1] = "999"
                with self.assertRaises(series.Invalid):
                    series.verify(case, altered)
            cert["precision"] = n + 1
            with self.assertRaises(series.Invalid):
                series.verify(case, cert)

    def test_false_product_even_if_candidate_and_claim_match(self):
        case = {"operation": "reciprocal", "f": {"precision": 3, "coefficients": [2, 1]}}
        cert = series.solve(case)
        cert.update(coefficients=["1/2", "-1/4", "9/8"], f_times_g=["1", "0", "2"])
        with self.assertRaisesRegex(series.Invalid, "unit.*degree 2"):
            series.verify(case, cert)
