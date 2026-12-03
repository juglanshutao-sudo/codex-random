import copy
import importlib.util
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


def problem(c=(0, 0, 1), p=2, e=4):
    return {"coefficients": list(c), "prime": p, "exponent": e}


def unfold(families):
    return sorted(first + i*step for first, step, count in families for i in range(count))


class OrchardTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(importlib.util.find_spec("checker"), "缺少独立验证器")
        from engine import new, advance
        from checker import verify
        self.new, self.advance, self.verify = new, advance, verify

    def solve(self, spec, budget=10000):
        state = self.new(spec)
        self.advance(state, budget)
        self.verify(state)
        return state

    def test_exhaustive_finite_root_oracle(self):
        for p, e, c in itertools.product((2, 3, 5), range(1, 5),
                                         itertools.product((-1, 0, 1), repeat=3)):
            state = self.solve(problem(c, p, e))
            direct = [x for x in range(p**e) if sum(a*x**i for i,a in enumerate(c)) % p**e == 0]
            self.assertEqual(state["status"], "complete")
            self.assertEqual(unfold(state["families"]), direct, (p, e, c))

    def test_all_prefixes_verified_and_resume_identically(self):
        for c,p,e in [((0,),3,3), ((9,),3,3), ((-7,0,1),3,4),
                      ((0,0,1),2,4), ((1,0,1),3,2), ((0,-1,0,1),5,3)]:
            expected = self.solve(problem(c,p,e))
            total = expected["seed_cursor"] + len(expected["branches"])
            for cut in range(total+1):
                partial = self.solve(problem(c,p,e), cut)
                self.assertEqual(partial["status"], "partial" if cut < total else "complete")
                clone = json.loads(json.dumps(partial))
                self.advance(clone, total-cut)
                self.assertEqual(clone, expected)
                self.verify(clone)

    def test_forged_checkpoints_and_proofs_are_rejected(self):
        state = self.solve(problem())
        partial = self.solve(problem(), 3)
        def attacks():
            for field in ("branches", "families", "seeds"):
                fake = copy.deepcopy(state)
                fake[field].pop()
                yield fake
            for field in ("q", "d", "root", "level"):
                fake = copy.deepcopy(state)
                fake["branches"][0][field] += 1
                yield fake
            fake = copy.deepcopy(state)
            fake["branches"].append(fake["branches"][0])
            yield fake
            for field, value in [("frontier", []), ("status", "complete"), ("seeds", [True]),
                                 ("seed_cursor", False), ("seed_cursor", 1)]:
                fake = copy.deepcopy(partial)
                fake[field] = value
                yield fake
            fake = copy.deepcopy(state)
            fake["families"][0][0] = False
            yield fake
        for fake in attacks():
            with self.assertRaises(ValueError):
                self.verify(fake)

    def test_invalid_inputs(self):
        for spec in [problem([],2,2),problem((1,),4,2),problem((1,),2,0),
                     problem((True,),2,1),problem((1,),257,2), problem((1,),2,129)]:
            with self.assertRaises(ValueError):
                self.new(spec)

    def test_singular_expansion_is_compact_with_small_budget(self):
        state = self.solve(problem((0,),251,120), 252)
        self.assertEqual(state["status"], "partial")
        self.assertEqual(state["frontier"][-1], [2,0,251,251])
        self.assertEqual(len(state["branches"]),1)

    def test_cli_restart_export_and_no_partial_overwrite(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as folder:
            directory = Path(folder)
            spec, cert, out = [directory/n for n in ("input.json","cert.json","roots.csv")]
            spec.write_text(json.dumps(problem()))
            def run(*args):
                return subprocess.run([sys.executable, "orchard.py", *args],
                                      capture_output=True, text=True)
            self.assertEqual(run("solve",spec,"-o",cert,"--budget","3").returncode,0)
            before = cert.read_bytes()
            self.assertNotEqual(run("export",cert,"-o",out).returncode,0)
            self.assertFalse(out.exists())
            self.assertNotEqual(run("resume",cert,"-o",cert,"--budget","-1").returncode,0)
            self.assertEqual(before,cert.read_bytes())
            self.assertEqual(run("resume",cert,"-o",cert,"--budget","99").returncode,0)
            self.assertEqual(run("verify",cert).returncode,0)
            self.assertEqual(run("inspect",cert).returncode,0)
            self.assertEqual(run("export",cert,"-o",out).returncode,0)
            values = [int(row.split(",")[1]) for row in out.read_text().splitlines()[1:]]
            self.assertEqual(sorted(values),[0,4,8,12])


class DetachedVerifierTest(unittest.TestCase):
    def test_external_problem_binding_and_untrusted_input(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as folder:
            directory = Path(folder)
            cert, spec = directory/"cert.json", directory/"spec.json"
            from engine import new, advance
            cert.write_text(json.dumps(advance(new(problem()), 20)))
            spec.write_text(json.dumps(problem((0,),3,1)))
            command = [sys.executable, "checker.py", str(cert), "--problem", str(spec)]
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode, 0)
            spec.write_text(json.dumps(problem()))
            self.assertEqual(subprocess.run(command,capture_output=True).returncode, 0)
            cert.write_text('{"format":1,"format":2}')
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode, 0)
