import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from experiment import compare
from oracle import all_four, random_profile
from problem import InputError, audit, validate_profile
from solver import solve
from verifier import verify

ROOT = Path(__file__).resolve().parents[1]


def sample(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


def cli(*args, stdin=""):
    return subprocess.run([sys.executable, str(ROOT / "roomrotor.py"), *args], cwd=ROOT,
                          input=stdin, text=True, capture_output=True,
                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))


class ProofTests(unittest.TestCase):
    def test_exhaustive_four(self):
        counts = compare(all_four())
        self.assertEqual((counts["profiles"], counts["stable"], counts["impossible"]), (1296, 1248, 48))
        for prefs in all_four():
            self.assertTrue(verify(prefs, solve(prefs))["verified"])

    def test_random_six_and_eight(self):
        for n, count in [(6, 200), (8, 80)]:
            reports = [random_profile(n, seed) for seed in range(count)]
            self.assertEqual(compare(reports)["mismatches"], 0)
            for prefs in reports:
                verify(prefs, solve(prefs))

    def test_example_certificates(self):
        for name, status in [("two-rotations", "stable"), ("no-solution", "impossible")]:
            prefs = sample(name)
            cert = json.loads((ROOT / "evidence" / (name + ".certificate.json")).read_text())
            self.assertEqual(cert, solve(prefs))
            self.assertEqual(verify(prefs, cert)["status"], status)
            self.assertEqual(sum(e["kind"] == "rotation" for e in cert["steps"]), 2)

    def test_proof_tampering(self):
        prefs = sample("no-solution")
        cert = solve(prefs)
        for field, value in [("status", {}), ("empty", []), ("steps", []), ("schema", False)]:
            with self.subTest(field=field), self.assertRaises(InputError):
                verify(prefs, dict(cert, **{field: value}))
        for i, step in enumerate(cert["steps"]):
            if step["kind"] == "rotation":
                changes = {"cycle": step["cycle"][:1], "removed": []}
            else:
                changes = {"from": "unknown", "to": [], "rejected": [None]}
            for field, value in changes.items():
                altered = copy.deepcopy(cert)
                altered["steps"][i][field] = value
                with self.subTest(i=i, field=field), self.assertRaises(InputError):
                    verify(prefs, altered)
        with self.assertRaises(InputError):
            verify(prefs, dict(cert, steps=cert["steps"] + [cert["steps"][0]]))

    def test_every_block_has_correct_ranks(self):
        prefs = {"a":["c","d","b"], "b":["d","c","a"], "c":["a","b","d"], "d":["b","a","c"]}
        report = audit(prefs, [["a","b"],["c","d"]])
        self.assertEqual([b["pair"] for b in report["blocking_pairs"]],
                         [["a","c"],["a","d"],["b","c"],["b","d"]])
        self.assertEqual(report["blocking_pairs"][0]["mutual_ranks"], [1,1])
        self.assertEqual(report["blocking_pairs"][0]["partner_ranks"], [3,3])
        self.assertTrue(audit(prefs, [["a","c"],["b","d"]])["stable"])

    def test_reject_bad_inputs(self):
        for p in [{}, None, {"x":[]}, {"a":[False],"b":["a"]}, sample("invalid-repeat"),
                  {"a":["a"],"b":["a"]}, {"\t":["b"],"b":["\t"]}]:
            with self.subTest(p=p), self.assertRaises(InputError):
                validate_profile(p)
        prefs = sample("two-members")
        for pairs in [[], None, [["松","松"]], [["松","竹"],["松","竹"]], [["松",[]]], [["竹","?"]]]:
            with self.subTest(pairs=pairs), self.assertRaises(InputError):
                audit(prefs, pairs)

    def test_reordered_json_members(self):
        prefs = sample("two-rotations")
        self.assertEqual(solve(prefs), solve(dict(reversed(list(prefs.items())))))


class CommandTests(unittest.TestCase):
    def test_stdin_unicode_round_trip(self):
        p = sample("two-members")
        run = cli("solve", "-", stdin=json.dumps(p,ensure_ascii=False))
        self.assertEqual(run.returncode, 0, run.stderr)
        result = cli("verify", "examples/two-members.json", "-", stdin=run.stdout)
        self.assertEqual(json.loads(result.stdout)["status"], "stable")

    def test_machine_pipes_are_utf8(self):
        raw = (ROOT / "examples/two-members.json").read_bytes()
        for codec in ("ascii", "cp1252"):
            env = dict(os.environ, PYTHONIOENCODING=codec)
            for path in ("-", "examples/two-members.json"):
                with self.subTest(codec=codec, path=path):
                    proc = subprocess.run([sys.executable, "roomrotor.py", "solve", path], cwd=ROOT,
                                          env=env, input=raw, capture_output=True)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(json.loads(proc.stdout.decode("utf-8"))["pairs"], [["松","竹"]])

    def test_help_and_diagnostics_are_utf8(self):
        for codec in ("ascii", "cp1252"):
            env = dict(os.environ, PYTHONIOENCODING=codec)
            for args in [[], ["solve"], ["audit"], ["verify"], ["census"], ["verify-census"]]:
                with self.subTest(codec=codec, args=args):
                    proc = subprocess.run([sys.executable, "roomrotor.py", *args, "--help"],
                                          cwd=ROOT, env=env, capture_output=True)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(proc.stderr, b"")
                    self.assertIn("偏好表" if args else "稳定搭档", proc.stdout.decode("utf-8"))
            error = subprocess.run([sys.executable, "roomrotor.py", "solve", "不存在.json"],
                                   cwd=ROOT, env=env, capture_output=True)
            self.assertEqual(error.returncode, 2)
            self.assertIn("不存在.json", error.stderr.decode("utf-8"))

    def test_audit_and_error_channels(self):
        result = cli("audit", "examples/two-rotations.json", "examples/candidate.json")
        self.assertFalse(json.loads(result.stdout)["stable"])
        for args, raw in [(("solve","-"),'{"a":["b"],"a":["c"],"b":["a"]}'),
                          (("solve","-"),"[]!"), (("audit","-","-"),""),
                          (("solve","examples/invalid-repeat.json"),""),
                          (("verify","examples/no-solution.json","-"),"{}"),
                          (("solve","missing-file.json"),"")]:
            r = cli(*args, stdin=raw)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, "")
            self.assertNotIn("Traceback", r.stderr)
