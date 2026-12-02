import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Interface(unittest.TestCase):
    def call(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "knot.py"), *args],
                              capture_output=True, text=True)

    def test_fit_witness_and_decimal_translation(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "obs.csv"
            sample.write_text("time,value\n9007199254740992,0\n"
                              "9007199254740992.1,0\n9007199254740992.2,3\n"
                              "9007199254740992.3,3\n")
            proc = self.call("fit", str(sample), "--epsilon", "1")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            offline = data["solutions"]["optimal"]
            self.assertEqual([v["source_row"] for v in offline["knots"]],[2,5])
            self.assertEqual(offline["witness"]["source_row"],3)
            self.assertEqual(offline["witness"]["fitted"],"1")
            self.assertEqual(offline["max_error"],"1")
            self.assertEqual(data["solutions"]["greedy"]["segments"],3)
            proc = self.call("frontier", str(sample), "--max-knots", "4")
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual([row["max_error"] for row in json.loads(proc.stdout)["curve"]],
                             ["1","1","0"])

    def test_malformed_and_domain_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "broken.csv"
            for content, word in [
                ("time,value\n0,2\n0,8\n", "row 3"),
                ("time,value\nNaN,1\n", "row 2"),
                ("value,time\n1,2\n", "header"),
                ("time,value\n", "observation"),
                ("time,value\n0,2,3\n", "row 2"),
            ]:
                sample.write_text(content)
                proc = self.call("fit", str(sample), "--epsilon", "0")
                self.assertEqual(proc.returncode,2)
                self.assertIn(word,proc.stderr)
                self.assertNotIn("Traceback",proc.stderr)
            sample.write_text("time,value\n2,4\n")
            proc = self.call("frontier", str(sample), "--max-knots", "2")
            self.assertEqual(proc.returncode,2)
            proc = self.call("fit", str(sample), "--epsilon", "-1")
            self.assertEqual(proc.returncode,2)
            proc = self.call("frontier", str(sample), "--max-knots", "1")
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["curve"][0]["segments"],0)
