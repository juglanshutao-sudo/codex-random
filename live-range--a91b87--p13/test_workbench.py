import copy
import random
import subprocess
import sys
import unittest
from pathlib import Path

from ir import parse
from machine import execute, source_machine
from verifier import check
from workbench import compare, compile_program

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

    def test_certificate_requires_json_integers(self):
        p = parse("entry:\n x = const 7\n dead = const 0\n ret x")
        r = compile_program(p, 1)
        for field in ("registers", "peak_live", "spill_slots"):
            for fake in (float(r[field]), bool(r[field])):
                with self.subTest(field=field, fake=fake), self.assertRaisesRegex(ValueError, "integer"):
                    check(p, {**r, field: fake}, 1)
        for witness in (False, True):
            q = copy.deepcopy(r)
            item = q["edges"][0] if witness else q["blocks"]["entry"]["instructions"][0]
            item["line"] = float(item["line"])
            with self.subTest(witness=witness), self.assertRaises(ValueError):
                check(p, q, 1)
        # The original reviewer fixture has a zero-valued slot field.
        p = parse("entry:\n x = const 7\n ret x")
        q = compile_program(p, 1)
        q["spill_slots"] = False
        with self.assertRaisesRegex(ValueError, "integer"):
            check(p, q, 1)

    def test_profile_sweep_and_cost_model(self):
        p = parse(LOOP)
        table = compare(p, [6, 2, 1, 2], [17], [7], 300)
        self.assertEqual((table["value"], table["steps"], table["profile_steps"]), (64, 136, 61))
        self.assertEqual([r["k"] for r in table["rows"]], [1, 1, 2, 2, 6, 6])
        baseline, profile = table["rows"][2:4]
        self.assertEqual((baseline["executed_loads"], baseline["executed_stores"]), (96, 38))
        self.assertEqual((profile["executed_loads"], profile["executed_stores"]), (61, 29))
        self.assertEqual((profile["static_loads"], profile["static_stores"]), (5, 7))
        for row in table["rows"][-2:]:
            self.assertEqual((row["spilled"],row["executed_loads"],row["executed_stores"]), ([],0,0))
        repeated = compare(p, [1,2,3,4], [7], [7], 300)
        for row in repeated["rows"]:
            predicted = sum(repeated["profile_accesses_if_spilled"][v] for v in row["spilled"])
            self.assertEqual(predicted, row["executed_loads"] + row["executed_stores"])

    def test_profile_mismatch_and_bad_inputs(self):
        p = parse(LOOP)
        table = compare(p, [2], [17], [0], 300)
        baseline, profiled = table["rows"]
        total = lambda row: row["executed_loads"] + row["executed_stores"]
        self.assertGreater(total(profiled), total(baseline))
        for budgets, args, training, limit in (([], [1], [1], 100), ([0], [1], [1], 100),
                                               ([2], [], [1], 100), ([2], [1], [], 100),
                                               ([2], [7], [0], 10)):
            with self.subTest(budgets=budgets), self.assertRaises(ValueError):
                compare(p, budgets, args, training, limit)

    def test_cli_bad_input(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT/"workbench.py"), "analyze", "-", "-k", "2"],
                                input="main:\nret undefined", text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("undefined", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
