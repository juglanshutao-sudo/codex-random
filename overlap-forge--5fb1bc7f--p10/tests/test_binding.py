import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from checker import verify
from spec import read_json

ROOT = Path(__file__).resolve().parents[1]


class ExternalBinding(unittest.TestCase):
    def test_cli_external_input_matrix(self):
        cert = ROOT / "evidence" / "chain-report.json"
        with tempfile.TemporaryDirectory(prefix="overlap-forge-binding-") as folder:
            external = Path(folder) / "source.json"
            for mode in ("verify", "explain"):
                command = [sys.executable, "-B", str(ROOT / "forge.py"), mode, str(cert)]
                self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
                values = [None, [], {}, {"alphabet": []}, read_json(ROOT / "examples/shortlex.json"),
                          read_json(ROOT / "examples/chain.json")]
                for index, value in enumerate(values):
                    with self.subTest(mode=mode, binding=value):
                        external.write_text(json.dumps(value))
                        proc = subprocess.run([*command, "--against", str(external)], capture_output=True, text=True)
                        self.assertEqual(proc.returncode, 0 if index == len(values)-1 else 2)
                        if proc.returncode:
                            self.assertFalse(proc.stdout)
                            self.assertIn("绑定", proc.stderr)

    def test_direct_explicit_null(self):
        report = read_json(ROOT / "evidence/chain-report.json")
        self.assertTrue(verify(report)["verified"])
        with self.assertRaisesRegex(ValueError, "绑定"):
            verify(report, None)
