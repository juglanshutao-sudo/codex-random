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

    def test_witness_does_not_expand_full_join(self):
        import tempfile
        names = list("ABCDEF")
        spec = {"attributes":names, "fds":[], "parts":[[c] for c in names]}
        rows = [[i] * 6 for i in range(6)]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"schema.json"
            path.write_text(json.dumps(spec))
            before = run("instance", path, "-", stdin=json.dumps(rows))
            self.assertEqual(before.returncode, 2)
            found = run("witness", path, "-", "--tuple", "[0,1,2,3,4,5]", stdin=json.dumps(rows))
            self.assertEqual(found.returncode, 0, found.stderr)
            result = json.loads(found.stdout)
            self.assertTrue(result["lossy_witness"])
            self.assertEqual([p["source_row"] for p in result["parts"]], list(range(1,7)))
            for candidate, expected in [([0]*6,"original"),([9]*6,"absent")]:
                out = run("witness", path, "-", "--tuple", json.dumps(candidate), stdin=json.dumps(rows))
                self.assertEqual(json.loads(out.stdout)["classification"], expected)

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
