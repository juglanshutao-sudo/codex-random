import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "tally.py"), *args],
                          text=True, capture_output=True)


class InterfaceTests(unittest.TestCase):
    def test_saved_project_and_json_evidence(self):
        result = cli(str(ROOT/"examples/ocr.json"), "rni11", "--target", "mill", "--json")
        self.assertEqual(result.returncode, 0)
        record = json.loads(result.stdout)
        self.assertEqual(record["cost"], "0.68")
        self.assertEqual(record["extra_cost"], "0.68")
        self.assertEqual([s["id"] for s in record["best"]["steps"]], ["rn/m", "i", "1/l", "1/l"])

    def test_exit_codes_and_exact_numeric_json(self):
        with tempfile.TemporaryDirectory() as d:
            model = Path(d)/"project.json"
            model.write_text('{"start":"a","final":{"a":0.100000001},"arcs":[]}')
            self.assertEqual(json.loads(cli(model, "", "--json").stdout)["cost"], "0.100000001")
            self.assertEqual(cli(model, "x").returncode, 1)
            self.assertEqual(cli(model, "", "--target", "x").returncode, 1)
            for data in ('{"start":"a","start":"a","final":{},"arcs":[]}',
                         '{"start":0.1,"final":{},"arcs":[]}', '[]', '{}', '{'):
                model.write_text(data)
                result = cli(model, "")
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
