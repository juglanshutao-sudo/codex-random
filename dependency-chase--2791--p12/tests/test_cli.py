import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run(*args, stdin=None):
    return subprocess.run([sys.executable, str(ROOT/"main.py"), *map(str, args)],
                          input=stdin, text=True, capture_output=True, cwd=ROOT)


class Interface(unittest.TestCase):
    def test_json_pipe_and_replay(self):
        path = ROOT/"examples"/"indirect.json"
        analyzed = run("analyze", path, "--json")
        self.assertEqual(analyzed.returncode, 0, analyzed.stderr)
        self.assertTrue(json.loads(analyzed.stdout)["preservation"]["preserved"])
        verified = run("replay", path, "-", stdin=analyzed.stdout)
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertIn("重放通过", verified.stdout)

    def test_punctuation_distinguishes_one_attribute_from_two(self):
        names = ["A, B", "A", "B"]
        fds = [{"lhs": ["A, B"], "rhs": ["A", "B"]}, {"lhs": ["A", "B"], "rhs": ["A, B"]}]
        spec = {"attributes": names, "fds": fds, "parts":[names]}
        report = run("analyze", "-", stdin=json.dumps(spec))
        self.assertEqual(report.returncode, 0)
        self.assertIn('{"A, B"}', report.stdout)
        self.assertIn('{A, B}', report.stdout)

    def test_input_errors(self):
        for raw in ('{', '{"attributes":[],"attributes":["A"]}', '[]'):
            got = run("analyze", "-", stdin=raw)
            self.assertEqual(got.returncode, 2, got)
            self.assertNotIn("Traceback", got.stderr)

    def test_instance_surplus_and_violations(self):
        lossy = ROOT/"examples"/"lossy.json"
        result = run("instance", lossy, "-", stdin="[[0,0,0],[1,0,1],[0,0,0]]")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data["legal"])
        self.assertEqual(data["distinct_rows"], 2)
        self.assertCountEqual(data["extra"], [[0,0,1],[1,0,0]])
        result = run("instance", lossy, "-", stdin="[[0,0,0],[0,1,1]]")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads(result.stdout)["legal"])

    def test_instance_empty_mixed_and_invalid(self):
        spec = ROOT/"examples"/"lossy.json"
        for rows in ([], [[1,"x",2]]):
            result = run("instance", spec, "-", stdin=json.dumps(rows))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["extra"], [])
        for rows in ([[0,0]], [[None,0,1]], [[True,0,0]]):
            result = run("instance", spec, "-", stdin=json.dumps(rows))
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("Traceback", result.stderr)
