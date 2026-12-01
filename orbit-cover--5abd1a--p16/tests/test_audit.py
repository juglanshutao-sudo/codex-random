import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class Audit(unittest.TestCase):
    def build(self, file, *args):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name) / "bundle"
        result = self.cli("compile", ROOT/"examples"/file, "--out", out, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return out

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"orbitcover.py"), *args],
                              capture_output=True, text=True)

    def test_fixed_and_global_symmetry(self):
        out = self.build("long-gallery.json")
        result = self.cli("audit", out)
        self.assertEqual(result.returncode, 0, result.stderr)
        facts = json.loads(result.stdout)
        self.assertEqual(facts["recount"], 8)
        self.assertEqual(facts["symmetry_classes_seen"], 2)
        self.assertEqual(facts["board_symmetries"], 4)
        self.assertEqual(facts["class_sizes"], {"4": 2})

    def test_incomplete_never_promoted(self):
        out = self.build("glass-arcade.json", "--max-solutions", "1")
        result = self.cli("audit", out)
        self.assertEqual(result.returncode, 0, result.stderr)
        facts = json.loads(result.stdout)
        self.assertIsNone(facts["recount"])
        self.assertFalse(facts["class_count_exact"])

    def test_certificate_downgrade_and_duplicate_forgery(self):
        out = self.build("glass-arcade.json")
        data = (out/"solutions.jsonl").read_text().splitlines()
        (out/"solutions.jsonl").write_text((data[0]+"\n")*len(data))
        self.assertNotEqual(self.cli("audit",out).returncode, 0)
        (out/"solutions.jsonl").write_text(data[0]+"\n")
        cert = json.loads((out/"certificate.json").read_text())
        cert.update(solution_count=1,verdict="unique")
        (out/"certificate.json").write_text(json.dumps(cert))
        result = self.cli("audit",out)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("recount", result.stderr)

    def test_invalid_witness_geometry(self):
        out = self.build("tidal-gate.json")
        w = json.loads((out/"solutions.jsonl").read_text())
        w[0]["cells"][0] = [100,100]
        (out/"solutions.jsonl").write_text(json.dumps(w)+"\n")
        result = self.cli("audit",out)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("witness", result.stderr)

if __name__ == "__main__":
    unittest.main()
