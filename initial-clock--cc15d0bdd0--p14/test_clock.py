import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
from language import compile_node, Diagnostic
from machine import Machine

ROOT = Path(__file__).resolve().parent


def ticks(source, frames):
    machine = Machine(compile_node(source))
    return [machine.step(frame)["outputs"] for frame in frames]


def program(body, outputs="a:int", inputs=""):
    return f"node test({inputs}) returns ({outputs}); let {body} tel"


class ClockTests(unittest.TestCase):
    def test_two_phase_schedule(self):
        node = compile_node((ROOT / "examples/phases.lus").read_text())
        self.assertEqual(node.order, {"initial": ["b", "a"], "later": ["a", "b"]})
        m = Machine(node)
        self.assertEqual([m.step({})["outputs"] for _ in range(3)], [{"a": 3, "b": 3}, {"a": 7, "b": 7}, {"a": 7, "b": 7}])

    def test_cycle_location(self):
        for expr, phase in [("a -> 5", "initial"), ("5 -> a", "later")]:
            with self.subTest(phase=phase), self.assertRaisesRegex(Diagnostic, rf"1:\d+: {phase} instantaneous cycle: a reads a"):
                compile_node(program("a = " + expr + ";"))

    def test_three_stream_cycle(self):
        with self.assertRaisesRegex(Diagnostic, "a reads b reads c reads a"):
            compile_node(program("a=b; c=a; b=c;", "a,b,c:int"))

    def test_nested_pre_captures(self):
        src = program("a=pre(pre(x+4));", inputs="x:int")
        rows = [r["a"] for r in ticks(src, [{"x": x} for x in (7, 19, 31, 41)])]
        self.assertTrue(all("undefined" in r for r in rows[:2]))
        self.assertEqual(rows[2:], [11, 23])

    def test_initializers_always_use_global_tick(self):
        src = program("a = if on then (100 -> (0 -> pre x)) else -1;", inputs="x:int; on:bool")
        self.assertEqual(ticks(src, [{"x": 7, "on": False}, {"x": 12, "on": True}]), [{"a": -1}, {"a": 7}])

    def test_two_undefined_sources_survive_arithmetic(self):
        src = program("a=(pre 1)+(pre 2);")
        rows = ticks(src, [{}, {}])
        self.assertEqual(len(rows[0]["a"]["undefined"]), 2)
        self.assertEqual(rows[1]["a"], 3)

    def test_conditional_definedness(self):
        src = program("a=if (pre on) then 20 else 10;", inputs="on:bool")
        self.assertIsInstance(ticks(src, [{"on": True}])[0]["a"], dict)
        src = program("a=if false then pre 1 else 42;")
        self.assertEqual(ticks(src, [{}]), [{"a": 42}])

    def test_bad_input_does_not_advance_clock(self):
        m = Machine(compile_node(program("a=x -> pre x;", inputs="x:int")))
        for frame in [[], {}, {"bad": 2}, {"x": True}]:
            with self.assertRaises(Diagnostic):
                m.step(frame)
        self.assertEqual(m.step({"x": 8})["outputs"]["a"], 8)

    def test_reject_malformed_programs(self):
        for body in ["a=z;", "a=pre z;", "a=4 -> false;", "a=true + 1;", "a=1; a=2;",
                     "a=1; x=2;", "", "a=3 / 2;", "a=if 1 then 2 else 3;"]:
            with self.subTest(body=body), self.assertRaises(Diagnostic):
                compile_node(program(body))

    def test_composition_precedence_and_types(self):
        src = program("a=-3 + 2*5; b=not (a=6) and a>=7;", "a:int; b:bool")
        self.assertEqual(ticks(src, [{}]), [{"a": 7, "b": True}])

    def test_table_orders_values_by_stream_declaration(self):
        args = [sys.executable, str(ROOT / "clock.py"), "run", "examples/ordered.lus",
                "--inputs", "examples/ordered.json"]
        text_result = subprocess.check_output(args, cwd=ROOT, text=True)
        header, *lines = [line.split() for line in text_result.splitlines()]
        self.assertEqual(header, ["tick", "left", "right", "delta"])
        by_name = [dict(zip(header, map(int, line))) for line in lines]
        rows = json.loads(subprocess.check_output(args + ["--json"], cwd=ROOT, text=True))["ticks"]
        self.assertEqual(by_name, [{"tick": row["tick"], **row["inputs"], **row["outputs"]} for row in rows])

    def test_input_buffer_reuse(self):
        m = Machine(compile_node(program("a=x;", inputs="x:int")))
        buffer = {"x": 5}
        first = m.step(buffer)
        buffer["x"] = 99
        second = m.step(buffer)
        self.assertEqual(first["inputs"], {"x": 5})
        self.assertEqual(first["outputs"], {"a": 5})
        self.assertEqual(second["inputs"], {"x": 99})

    def test_public_cli(self):
        def cli(*args):
            return subprocess.run([sys.executable, str(ROOT / "clock.py"), *args], cwd=ROOT,
                                  capture_output=True, text=True)
        result = cli("run", "examples/pickup.lus", "--inputs", "examples/run.json", "--registers", "--strict", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)["ticks"]
        self.assertEqual([r["outputs"]["shown"] for r in rows], [-1, -1, 13, -1, 34])
        self.assertEqual(rows[1]["cells"]["6:24"], {"read": 8, "write": 13})
        holes = cli("run", "examples/holes.lus", "--inputs", "examples/holes.json", "--strict")
        self.assertEqual(holes.returncode, 1, holes.stderr)
        invalid = cli("check", "examples/cycle.lus")
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("4:15: later instantaneous cycle", invalid.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
