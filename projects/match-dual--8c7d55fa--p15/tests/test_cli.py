import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args, data=None):
    return subprocess.run([sys.executable, "-B", *map(str, args)], input=data,
                          capture_output=True, text=True, check=False)


class CommandLine(unittest.TestCase):
    def test_verifier_as_single_file_and_stdin(self):
        with tempfile.TemporaryDirectory() as folder:
            checker = shutil.copy(ROOT / "verify.py", folder)
            for name in ("lab-shift", "outage", "ortools-reference"):
                instance = ROOT / "examples" / (name + ".json")
                solver = run(ROOT / "solve.py", "-", data=instance.read_text())
                self.assertEqual(solver.returncode, 0, solver.stderr)
                saved = ROOT / "examples" / (name + ".proof.json")
                self.assertEqual(json.loads(solver.stdout), json.loads(saved.read_text()))
                review = run(checker, instance, "-", data=solver.stdout)
                self.assertEqual(review.returncode, 0, review.stderr)
                self.assertEqual(json.loads(review.stdout)["verified"], json.loads(solver.stdout)["status"])

    def test_bad_input_rejected(self):
        invalid = [
            b'{}', b'[]', b'{', b'{"tasks":[],"tasks":[],"resources":[],"costs":[]}',
            b'{"tasks":["x"],"resources":["y"],"costs":[[false]]}',
            b'{"tasks":["x"],"resources":["y"],"costs":[[3.5]]}',
            b'{"tasks":["x"],"resources":["y"],"costs":[[NaN]]}',
            b'{"tasks":["x","x"],"resources":[],"costs":[[],[]]}',
            b'{"tasks":["x"],"resources":[" y"],"costs":[[1]]}',
            b'{"tasks":["x"],"resources":["y"],"costs":[[]]}',
            b'{"tasks":["x"],"resources":["y"],"costs":[[' + b'1'*1001 + b']]}',
            b'{"tasks":[],"resources":[],"costs":[],"comment":"extra"}', b'\xff'
        ]
        for raw in invalid:
            with self.subTest(raw=raw[:80]):
                result = subprocess.run([sys.executable, "-B", ROOT / "solve.py", "-"],
                                        input=raw, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"Traceback", result.stderr)

    def test_proof_rejections_exit_nonzero(self):
        instance = ROOT / "examples/lab-shift.json"
        proof = json.loads((ROOT / "examples/lab-shift.proof.json").read_text())
        cases = ["{", "[]", '{"status":"optimal","status":"optimal"}',
                 json.dumps({**proof, "cost": proof["cost"] + 1})]
        for data in cases:
            result = run(ROOT / "verify.py", instance, "-", data=data)
            self.assertEqual((result.returncode, result.stdout), (2, ""))
            self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(run(ROOT / "verify.py", "-", "-", data="").returncode, 2)
