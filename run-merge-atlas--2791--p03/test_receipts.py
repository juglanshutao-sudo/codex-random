import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import atlas


def verify_cli(path, *options):
    return subprocess.run([sys.executable, "-B", "atlas.py", "verify", str(path), *options],
                          capture_output=True, text=True)


class ReceiptTests(unittest.TestCase):
    @staticmethod
    def document(weights=(3, 1, 7, 2)):
        result = atlas.analyze(list(weights), 3)
        result["disk"] = atlas.disk_verify(result)
        return result

    def test_bad_receipts(self):
        original = self.document()
        for path, value in [
            (["disk"], None), (["disk", "expected_sha256"], "bogus"),
            (["disk", "shortest", "written"], -1), (["disk", "shortest", "written"], 999999),
            (["disk", "shortest", "written"], 16.0), (["disk", "shortest", "sha256"], "0"*64),
            (["disk", "shortest", "step_bytes"], [2,14]), (["disk", "shortest", "step_bytes"], [3.0,13]),
            (["disk", "shortest", "final_bytes"], 14), (["disk", "shortest"], []),
        ]:
            with self.subTest(path=path, value=value):
                bad = copy.deepcopy(original)
                target = bad
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                with self.assertRaises(ValueError):
                    atlas.verify(bad)
        for key in ["written","step_bytes","sha256","final_bytes"]:
            bad = copy.deepcopy(original)
            del bad["disk"]["shortest"][key]
            with self.assertRaises(ValueError):
                atlas.verify(bad)

    def test_cli_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "results.json"
            for values in [[0], [1, 1, 2, 5], [11] * 9]:
                doc = self.document(values)
                for with_receipt in [True, False]:
                    if not with_receipt:
                        del doc["disk"]
                    path.write_text(json.dumps(doc))
                    cli = verify_cli(path)
                    self.assertEqual(cli.returncode, 0, cli.stderr)
                    result = json.loads(cli.stdout)
                    self.assertIs(result["plan_verified"], True)
                    self.assertEqual(result["disk_receipt"], "consistent" if with_receipt else "absent")
                    self.assertEqual(result["budgets_checked"], len(values) if len(values)<=8 else 0)

    def test_malformed_json(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "results.json"
            for malformed in ['[]', 'null', '{"schema":1,"schema":1}', '{"schema":NaN}']:
                path.write_text(malformed)
                proc = verify_cli(path)
                self.assertEqual(proc.returncode, 2)
                self.assertNotIn("Traceback", proc.stderr)
