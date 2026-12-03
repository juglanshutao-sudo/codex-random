import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parent


class LabTests(unittest.TestCase):
    def cli(self, *args, data=None):
        return subprocess.run([sys.executable, "-B", str(ROOT/"room.py"), *args],
                              input=data, capture_output=True, text=True)

    def test_witness_requires_full_local_projection(self):
        result = self.cli("witness", "--json")
        self.assertEqual(0, result.returncode, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["commit"]["local"], report["abort"]["local"])
        self.assertEqual(["PREPARED","ABORT"], report["abort"]["final"]["A"])
        self.assertEqual(["PREPARED","COMMIT"], report["commit"]["final"]["A"])

    def test_export_reopen_refuse_overwrite_and_detect_tampering(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp)/"replay.json"
            args = ["run", str(ROOT/"examples"/"partial.json"), "--export", str(path)]
            self.assertEqual(0, self.cli(*args).returncode)
            self.assertNotEqual(0, self.cli(*args).returncode)
            self.assertEqual(0, self.cli("replay", str(path)).returncode)
            trace = json.loads(path.read_text())
            trace["steps"][0]["result"] = "altered"
            path.write_text(json.dumps(trace))
            self.assertNotEqual(0, self.cli("replay", str(path)).returncode)

    def test_branch_from_manual_cut(self):
        r = self.cli("step", str(ROOT/"examples"/"partial.json"), data="n\ndo crash C\nshow C\nq\n")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("宕机",r.stdout)

    def test_checker_independent_oracle(self):
        self.assertTrue((ROOT/"check.py").is_file(), "缺少独立观察器")
        from check import audit
        for logs in [
            {"C":["BEGIN","COMMIT"],"A":["PREPARED"],"B":[]},
            {"C":["BEGIN","COMMIT"],"A":["PREPARED","COMMIT"],"B":["PREPARED","ABORT"]}]:
            with self.assertRaises(AssertionError):
                audit(logs)
