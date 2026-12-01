import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([sys.executable, "rendeztrace.py", *args], cwd=ROOT,
                          capture_output=True, text=True)


class CliTests(unittest.TestCase):
    def test_certificate_round_trip(self):
        source = "examples/dispatch.rv"
        cert = run("witness", source, "deadlock")
        self.assertEqual(cert.returncode, 0, cert.stderr)
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "w.json"
            file.write_text(cert.stdout)
            checked = run("replay", source, file)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn("Worker at action 1", checked.stdout)
            for bad in ["{}", "[", '{"pc":1,"pc":2}']:
                file.write_text(bad)
                self.assertEqual(run("replay", source, file).returncode, 2)

    def test_output_codes(self):
        source = "examples/dispatch.rv"
        incomplete = run("analyze", source, "--limit", "1", "--json")
        self.assertEqual(incomplete.returncode, 3)
        self.assertEqual(json.loads(incomplete.stdout)["omitted_edges"], 2)
        self.assertEqual(run("witness", source, "complete", "--limit", "1").returncode, 3)
        self.assertEqual(run("witness", source, "deadlock", "--limit", "3").returncode, 0)
        self.assertEqual(run("witness", "examples/crossed.rv", "complete").returncode, 1)
        self.assertEqual(run("analyze", "examples/absent.rv").returncode, 2)
