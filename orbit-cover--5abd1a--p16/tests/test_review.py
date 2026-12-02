import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
import json

ROOT = Path(__file__).resolve().parents[1]

class ReviewRegressions(unittest.TestCase):
    def run_raw(self, raw, *opts):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        path = base/"source.json"
        path.write_text(raw)
        out = base/"result"
        result = subprocess.run([sys.executable, str(ROOT/"orbitcover.py"),"compile",str(path),"--out",str(out),*opts],
                                capture_output=True,text=True)
        return result,out

    def test_mismatch_proof_survives_zero_budget(self):
        raw = '{"version":1,"title":"Misfit","reflections":true,"board":["###"],"pieces":[{"name":"D","shape":["##"],"count":1}]}'
        result,out = self.run_raw(raw,"--timeout","0")
        self.assertEqual(result.returncode, 0, result.stderr)
        facts=json.loads((out/"certificate.json").read_text())
        self.assertEqual((facts["exhaustive"],facts["verdict"],facts["stop_reason"]), (True,"impossible","area_mismatch"))

    def test_duplicate_fields_rejected_at_every_depth(self):
        raw = '{"version":1,"title":"Double","reflections":true,"board":["##"],"pieces":[{"name":"D","shape":["##"],"count":1}]}'
        for original,duplicate in [('"board":','"board":["###"],"board":'),('"count":','"count":2,"count":')]:
            with self.subTest(field=original):
                result,out = self.run_raw(raw.replace(original,duplicate))
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("duplicate",result.stderr)
                self.assertFalse(out.exists())
