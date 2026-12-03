"""Exercise the CLI boundaries used by people and by review."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


def invoke(*args):
    return subprocess.run([sys.executable, "-B", *args], text=True, capture_output=True)


class ReplayTests(unittest.TestCase):
    def test_certificate_import_and_raw_inputs(self):
        same = [["scan","x"]]*3
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"input.json"
            for value, expected in [
                ({"format":"unsupported/version","result":"different","word":same},2),
                ({"format":"freshword/1","result":"different","word":same},2),
                ({"format":"freshword/1","result":"different","word":same,"extra":1},2),
                (same,0)
            ]:
                path.write_text(json.dumps(value))
                result = invoke("freshword.py","replay","examples/left.json","examples/right.json",str(path))
                self.assertEqual(result.returncode,expected,result.stderr)
                if expected == 0:
                    trace = json.loads(result.stdout)
                    self.assertFalse(trace["left"]["accept"])
                    self.assertFalse(trace["right"]["accept"])
        genuine = invoke("freshword.py","replay","examples/left.json","examples/right.json",
                         "evidence/different.json")
        self.assertEqual(genuine.returncode,0,genuine.stderr)
