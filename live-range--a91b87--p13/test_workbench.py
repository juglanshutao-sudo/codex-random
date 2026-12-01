import copy
import random
import subprocess
import sys
import unittest
from pathlib import Path

from ir import parse
from machine import execute, source_machine
from verifier import check
from workbench import compile_program

ROOT = Path(__file__).parent
LOOP = (ROOT / "examples/loop.ir").read_text()
JOIN = (ROOT / "examples/join.ir").read_text()


class WorkbenchTests(unittest.TestCase):
    def test_loop_against_math_and_witnesses(self):
        blocks = parse(LOOP)
        for k in range(1, 8):
            report = compile_program(blocks, k)
            self.assertEqual(set(report["blocks"]["head"]["in"]), {"n", "i", "one", "parity", "sum"})
            self.assertGreater(len(report["iterations"]), 2)
            self.assertEqual(report["peak_live"], 6)
            self.assertEqual(report["spill_slots"], max(0, 6-k))
            for n in range(-1, 16):
                result = execute(blocks, report["machine"], [n], 500)
                self.assertEqual(result["value"], sum(range(1, n, 2)))
                self.assertEqual(result["load"] > 0, k < 6)

    def test_branch_join(self):
        blocks = parse(JOIN)
        for k in (1, 2, 8):
            r = compile_program(blocks, k)
            self.assertEqual(r["blocks"]["join"]["in"], ["v", "x"])
            for c in (0, 1):
                self.assertEqual(execute(blocks, r["machine"], [c], 10)["value"], 21 if c else 7)

    def test_dead_write_must_not_clobber(self):
        p = parse("b:\nx = const 5\ndead = const 77\nret x")
        r = compile_program(p, 1)
        self.assertEqual(r["peak_live"], 1)
        self.assertEqual(r["spill_slots"], 1)
        self.assertEqual(r["edges"][0]["pair"], ["dead", "x"])
        self.assertEqual(execute(p, r["machine"], [], 6)["value"], 5)

    def test_overwrite_and_double_read(self):
        p = parse("b:\nx = const 12\nx = mul x x\nx = copy x\nret x")
        r = compile_program(p, 1)
        self.assertEqual(r["spill_slots"], 0)
        self.assertEqual(execute(p, r["machine"], [], 5)["value"], 144)

    def test_rejected_ir(self):
        for text in ("", "x:", "b:\njmp b\nret v", "b:\njmp missing", "b:\njmp b\nd:\njmp d",
                     "b:\nx = const z\nret x", "b:\nx = arg -1\nret x", "b:\njmp b\nb:\njmp b",
                     "b:\nx = add a\nret x", "b:\nret x", JOIN.replace("v = sub x x", "z = sub x x")):
            with self.subTest(text=text), self.assertRaises(ValueError):
                compile_program(parse(text), 2)

    def test_mutated_certificate(self):
        p = parse(JOIN)
        r = compile_program(p, 1)
        changes = [
            lambda q: q["edges"].pop(),
            lambda q: q["edges"][0].update(line=-10),
            lambda q: q.update(peak_live=0),
            lambda q: q["blocks"]["join"].update(**{"in": []}),
            lambda q: q["homes"].update(x="r4"),
            lambda q: q["homes"].update(x=q["homes"]["v"]),
            lambda q: q["machine"]["entry"][0].clear(),
            lambda q: q["machine"]["left"][-1][-1].__setitem__(1, "entry"),
            lambda q: q["machine"]["entry"][0][0].__setitem__(-1, "7"),
        ]
        for change in changes:
            with self.subTest(change=change):
                q = copy.deepcopy(r)
                change(q)
                with self.assertRaises((ValueError, KeyError)):
                    check(p, q, 1)

    def test_branch_and_loop_execution_limits(self):
        p = parse("st:\njmp st")
        r = compile_program(p, 100)
        with self.assertRaisesRegex(ValueError, "reached 11"):
            execute(p, r["machine"], [], 11)
        with self.assertRaisesRegex(ValueError, "missing argument"):
            p = parse(JOIN)
            execute(p, source_machine(p), [], 10)

    def test_seeded_program_equivalence(self):
        rng = random.Random(691)
        for _ in range(60):
            keys = ["a", "b", "c", "d", "e"]
            lines = ["b:"] + [f"{v} = const {rng.randrange(-3,4)}" for v in keys]
            for _ in range(10):
                op = rng.choice(["add", "sub", "lt", "eq", "mul"])
                lines.append(f"{rng.choice(keys)} = {op} {rng.choice(keys)} {rng.choice(keys)}")
            p = parse("\n".join(lines + ["ret " + rng.choice(keys)]))
            expected = execute(p, source_machine(p), [], 20)["value"]
            for k in (1, 2, 4):
                r = compile_program(p, k)
                self.assertEqual(execute(p, r["machine"], [], 20)["value"], expected)

    def test_cli_bad_input(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT/"workbench.py"), "analyze", "-", "-k", "2"],
                                input="main:\nret undefined", text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("undefined", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
