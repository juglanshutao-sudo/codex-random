import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.format import assemble
from src.witness import witnesses


def sample(name):
    return assemble((ROOT / "examples" / (name + ".asm")).read_text())


class WitnessTests(unittest.TestCase):
    def replay(self, record):
        command = record["replay"]
        r = subprocess.run([sys.executable, "-B", *command[1:]], cwd=ROOT,
                           text=True, capture_output=True)
        trace = json.loads(r.stdout)
        self.assertEqual(trace["status"], record["run_status"])
        length = record["path_length"]
        self.assertEqual([(t["pc"], t["via"]) for t in trace["trace"][:length]], record["observed_prefix"])
        return trace

    def test_two_failures_required(self):
        p = sample("retry-leak")
        w = witnesses(p, "examples/retry-leak.asm", 100)["witnesses"][0]
        self.assertEqual(w["outcome"], "replayed")
        self.assertEqual([(s["name"], s["attempt"], s["outcome"]) for s in w["selectors"]],
                         [("read", 1, "hit"), ("read", 2, "hit")])
        r = self.replay(w)
        self.assertEqual((r["reason"], r["releases"]), ("exception-leak", {"1": 0}))

    def test_join_both_frames(self):
        ws = witnesses(sample("join"), "examples/join.asm", 100)["witnesses"]
        self.assertEqual([w["observed_frame"]["owned"] for w in ws], [["bus"], ["track"]])
        for w in ws:
            self.assertEqual(w["outcome"], "replayed")
            self.replay(w)

    def test_unreachable_constant_branch(self):
        ws = witnesses(sample("conservative"), "examples/conservative.asm", 100)["witnesses"]
        self.assertEqual([w["outcome"] for w in ws], ["replayed", "infeasible-path"])
        self.assertEqual(ws[1]["branch_conflict"]["computed"], True)

    def test_frame_contract_loop(self):
        p = assemble("top:\ncoin\nbranch exit\npush 9\njump top\nexit:\nret")
        ws = witnesses(p, "test.asm", 10)["witnesses"]
        self.assertEqual([w["outcome"] for w in ws], ["replayed", "replayed"])
        self.assertEqual(ws[1]["observed_frame"]["stack"], ["int"])
        self.assertEqual(ws[1]["observed_prefix"][-1], (0, "taken"))

    def test_budget_concrete_vs_unknown(self):
        p = sample("retry-leak")
        length = len(witnesses(p, "test.asm", 100)["diagnostic"]["path"])
        for steps, expected in ((length-1, "budget-unobserved"), (length, "replayed")):
            self.assertEqual(witnesses(p, "test.asm", steps)["witnesses"][0]["outcome"], expected)

    def test_branch_at_falloff(self):
        p = assemble("start:\ncoin\nbranch start")
        w = witnesses(p, "test.asm", 2)["witnesses"][0]
        self.assertEqual((w["outcome"], w["run_reason"]), ("replayed", "fall-off"))

    def test_diagnostics_across_opcode_boundaries(self):
        cases = [("push 1\nret", "return-stack"), ("throw IO", "effect"),
                 ("slot t\nopen t\nopen t", "overwrite"), ("slot t\nclose t", "empty-owner"),
                 ("drop", "stack"), ("slot t\nopen t\nret", "return-leak"),
                 ("jump a\nscope s\na:\nend s\nret","scope-entry")]
        for source, code in cases:
            with self.subTest(code=code):
                w = witnesses(assemble(source), "a.asm", 20)["witnesses"][0]
                self.assertEqual(w["outcome"], "replayed")
        self.assertEqual(witnesses(sample("scope"), "s.asm", 20)["witnesses"][0]["outcome"], "replayed")

    def test_cli_bytecode_witness(self):
        from tempfile import TemporaryDirectory
        p = sample("retry-leak")
        with TemporaryDirectory() as t:
            bytecode = Path(t) / "example.ulb"
            bytecode.write_text(json.dumps(p.obj))
            r = subprocess.run([sys.executable, "-B", "ledger.py", "witness", str(bytecode)],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            w = json.loads(r.stdout)["witnesses"][0]
            self.assertEqual(w["outcome"], "replayed")
            run = subprocess.run([sys.executable, "-B", *w["replay"][1:]], cwd=ROOT,
                                 capture_output=True, text=True)
            self.assertEqual(json.loads(run.stdout)["reason"], "exception-leak")
