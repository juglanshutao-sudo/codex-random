import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.run([sys.executable, "-B", "-m", "tokenreach", *map(str, args)],
                          cwd=ROOT, text=True, capture_output=True, check=False)


class Workflow(unittest.TestCase):
    def test_graph_restore_replay_and_tamper(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            report = Path(temp, "report.json")
            dot = Path(temp, "graph.dot")
            sample = ROOT / "examples/parallel.json"
            run = cli("explore", sample, "--target", '{"delivered":1}',
                      "--json", report, "--dot", dot)
            self.assertEqual(run.returncode, 0, run.stderr)
            data = json.loads(report.read_text())
            self.assertEqual((len(data["nodes"]), len(data["edges"])), (5, 5))
            self.assertEqual(data["deadlock"]["witness"]["steps"], ["inspect", "seal", "ship"])
            self.assertIn("digraph", dot.read_text())
            self.assertEqual(json.loads(cli("restore", report).stdout), json.loads(sample.read_text()))
            self.assertEqual(cli("replay", report, "--kind", "target").returncode, 0)
            data["target"]["witness"]["markings"][1][0] = 99
            report.write_text(json.dumps(data))
            rejected = cli("replay", report, "--kind", "target")
            self.assertEqual(rejected.returncode, 2)
            self.assertIn("第 1 步", rejected.stderr)

    def test_truncated_state_is_not_a_deadlock(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            path = Path(temp, "out.json")
            result = cli("explore", "examples/buffer.json", "--max-depth", 0, "--json", path)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(path.read_text())
            self.assertFalse(data["complete"])
            self.assertEqual(data["omissions"], {"depth": 1, "states": 0})
            self.assertEqual(data["deadlock"]["verdict"], "unknown")
            self.assertFalse(data["nodes"][0]["deadlock"])
            self.assertEqual(cli("replay", path).returncode, 2)

    def test_step_reports_missing_tokens(self):
        cmd = cli("step", "examples/buffer.json", "consume_pair")
        self.assertEqual(cmd.returncode, 2, cmd.stderr)
        self.assertIn("stock", cmd.stderr)
        self.assertIn("2", cmd.stderr)

    def test_query_and_input_errors(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            bad = Path(temp, "bad.json")
            for content in ['{"places":[]}', '{"places": [], "places": []}', '[1, 2]']:
                bad.write_text(content)
                result = cli("explore", bad)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(cli("explore", "examples/buffer.json", "--target", '{"bad":1}').returncode, 2)
