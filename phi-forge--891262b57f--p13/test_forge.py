import contextlib
import copy
import io
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from compiler import analyze, build, verify
from forge import main
from ir import Diagnostic, read
from runtime import mutable_run, ssa_run

ROOT = Path(__file__).parent


def fixture(name):
    return read(ROOT / "examples" / (name + ".json"))


class Differential(unittest.TestCase):
    def check_cases(self, name, arguments, oracle):
        p = fixture(name)
        s = build(p)
        count = 0
        for args in arguments:
            with self.subTest(name=name, args=args):
                value, path = mutable_run(p, args, 1000)
                self.assertEqual(value, oracle(*args))
                self.assertEqual((value, path), ssa_run(s, args, 1000))
            count += 1
        print(f"{name}: {count} oracle/source/SSA cases")

    def test_diamond(self):
        self.check_cases("diamond", itertools.product(range(-8, 9)), abs)

    def test_iterated_frontier(self):
        self.check_cases("nested", itertools.product(range(-2, 3), repeat=2),
                         lambda a, b: (5 if b else 9) if a else 12)
        s = build(fixture("nested"))
        self.assertEqual({b for b, block in s["blocks"].items() if block["phi"]}, {"inner", "done"})

    def test_loop(self):
        self.check_cases("triangle", itertools.product(range(-3, 13)), lambda n: sum(range(1, n + 1)))
        self.assertEqual(analyze(fixture("triangle"))["head"]["frontier"], ["head"])

    def test_swap(self):
        self.check_cases("swap", itertools.product(range(-2, 3), range(-2, 3), range(-2, 8)),
                         lambda a, b, n: 100*b+a if max(n, 0) % 2 else 100*a+b)

    def test_edge_simultaneity(self):
        p = fixture("parallel.ssa")
        self.assertTrue(verify(p)["verified"])
        for n in range(8):
            value, _ = ssa_run(p, [2, 7, n], 100)
            self.assertEqual(value, 702 if n % 2 else 207)

    def test_self_loop(self):
        p = {"kind": "mutable", "entry": "e", "params": ["i"], "blocks": {
            "e": {"code": [], "term": ["jmp", "h"]},
            "h": {"code": [["i", "sub", "i", 1], ["again", "lt", 0, "i"]], "term": ["br", "again", "h", "z"]},
            "z": {"code": [], "term": ["ret", "i"]}}}
        s = build(p)
        self.assertEqual(len(s["blocks"]["h"]["phi"]), 1)
        self.assertEqual(ssa_run(s, [3], 5), (0, ["e", "h", "h", "h", "z"]))
        with self.assertRaisesRegex(Diagnostic, "fuel=4"):
            ssa_run(s, [3], 4)


class Validation(unittest.TestCase):
    def test_undefined_on_one_edge(self):
        with self.assertRaisesRegex(Diagnostic, "edge no -> join: x may be uninitialized"):
            build(fixture("uninitialized"))

    def test_dead_assignment_needs_no_phi(self):
        p = fixture("uninitialized")
        p["blocks"]["join"]["term"] = ["ret", 3]
        self.assertEqual(verify(build(p))["phis"], 0)

    def test_unreachable_and_bad_entry(self):
        p = fixture("triangle")
        p["blocks"]["lost"] = {"code": [], "term": ["ret", 12]}
        with self.assertRaisesRegex(Diagnostic, "unreachable blocks: lost"):
            build(p)
        p["blocks"]["lost"]["term"] = ["jmp", "entry"]
        with self.assertRaisesRegex(Diagnostic, "entry has predecessors"):
            build(p)

    def test_bad_cfg_and_operands(self):
        for term in (["ret", True], ["jmp", ["bad"]], ["br", 0, "entry"], ["halt"]):
            p = fixture("diamond")
            p["blocks"]["entry"]["term"] = term
            with self.subTest(term=term), self.assertRaises(Diagnostic):
                build(p)

    def test_bad_phi_predecessors(self):
        s = build(fixture("diamond"))
        incom = next(iter(s["blocks"]["done"]["phi"].values()))
        del incom["negative"]
        with self.assertRaisesRegex(Diagnostic, "predecessors"):
            verify(s)

    def test_bad_edge_dominance(self):
        s = build(fixture("diamond"))
        incom = next(iter(s["blocks"]["done"]["phi"].values()))
        incom["negative"] = incom["positive"]
        with self.assertRaisesRegex(Diagnostic, "edge negative -> done.*does not dominate"):
            verify(s)

    def test_use_before_definition_and_double_definition(self):
        s = build(fixture("diamond"))
        ins = s["blocks"]["entry"]["code"][0]
        ins[2] = ins[0]
        with self.assertRaisesRegex(Diagnostic, "does not dominate"):
            verify(s)
        ins[0] = s["params"][0]
        with self.assertRaisesRegex(Diagnostic, "duplicate definition"):
            verify(s)

    def test_compilation_is_repeatable_and_preserves_source(self):
        p = fixture("swap")
        original = copy.deepcopy(p)
        self.assertEqual(build(p), build(p))
        self.assertEqual(original, p)

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            f = Path(directory, "bad.json")
            f.write_text('{"entry": "a", "entry": "b"}')
            with self.assertRaisesRegex(Diagnostic, "duplicate JSON key"):
                read(f)

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            f = Path(directory, "result.json")
            with f.open("w") as out, contextlib.redirect_stdout(out):
                self.assertEqual(main(["compile", str(ROOT/"examples/triangle.json")]), 0)
            capture = io.StringIO()
            with contextlib.redirect_stdout(capture):
                self.assertEqual(main(["run-ssa", str(f), "4", "--trace"]), 0)
            data = json.loads(capture.getvalue())
            self.assertEqual(data["ssa_return"], 10)
            self.assertEqual(data["phi_selections"][-1]["edge"], ["body", "head"])
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(main(["run-ssa", str(f)]), 2)
            self.assertIn("expected 1 integer arguments", errors.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
