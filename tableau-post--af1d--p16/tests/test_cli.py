import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "post.py"), *map(str, args)],
                          input=stdin, capture_output=True, text=True, check=False)


class SavedWorkflow(unittest.TestCase):
    def test_save_reopen_verify_and_step(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            pair = Path(tmp) / "pair.json"
            recovered = Path(tmp) / "word.json"
            source = ROOT / "examples/mailroom.json"
            a = run_cli("forward", source, "-o", pair, "--trace")
            self.assertEqual(a.returncode, 0, a.stderr)
            moves = [json.loads(line) for line in a.stderr.splitlines()]
            self.assertEqual(moves[6]["route"], [[1, 2, "B", "A"], [2, 1, "C", "B"], [3, 1, None, "C"]])
            b = run_cli("reverse", pair, "-o", recovered, "--trace")
            self.assertEqual(b.returncode, 0, b.stderr)
            self.assertEqual(json.loads(recovered.read_text()), json.loads(source.read_text()))
            self.assertEqual(json.loads(b.stderr.splitlines()[0])["step"], 9)
            c = run_cli("verify", pair, "--expect", recovered)
            self.assertEqual(c.returncode, 0, c.stderr)
            self.assertTrue(json.loads(c.stdout)["word_compared"])
            for args, fragment in ((["--step", "7"], '"B" -> "A"'),
                                   (["--backward", "--step", "3"], '"A" -> "B"'),
                                   (["--step", "0"], "(empty)")):
                report = run_cli("inspect", pair, *args)
                self.assertEqual(report.returncode, 0, report.stderr)
                self.assertIn(fragment, report.stdout)

    def test_hand_pair_and_pipe(self):
        raw = '{"P":[[-8,-8],[3]],"Q":[[1,3],[2]]}'
        b = run_cli("reverse", "-", stdin=raw)
        self.assertEqual(b.returncode, 0, b.stderr)
        self.assertEqual(json.loads(b.stdout), [3, -8, -8])
        a = run_cli("forward", "-", stdin=b.stdout)
        self.assertEqual(json.loads(a.stdout)["Q"], [[1, 3], [2]])
        self.assertEqual(json.loads(run_cli("forward", "--word", "[]").stdout)["P"], [])

    def test_corrupt_records_do_not_replace_output(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            output = Path(tmp) / "report"
            output.write_text("existing")
            doc = json.loads(run_cli("forward", "--word", "[7]").stdout)
            doc["certificate"]["growth_cells"] = [[True, 1]]
            for payload in [json.dumps(doc), '{"P":[],"P":[],"Q":[]}', 'null', '[', '{"P":[[]],"Q":[[]]}']:
                attempt = run_cli("reverse", "-o", output, stdin=payload)
                self.assertEqual(attempt.returncode, 2)
                self.assertIn("tableau-post:", attempt.stderr)
                self.assertEqual(output.read_text(), "existing")
