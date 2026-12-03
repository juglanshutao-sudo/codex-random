import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
from language import compile_node, Diagnostic
from machine import Machine
from causal import explain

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

    def test_why_crosses_a_delay_to_its_true_origin(self):
        node = compile_node((ROOT / "examples/chain.lus").read_text())
        rows = json.loads((ROOT / "examples/chain.json").read_text())
        report = explain(node, rows, "y", 1)
        facts = report["facts"]
        self.assertEqual([(f["label"], f["tick"]) for f in facts],
                         [("y", 1), ("gate", 1), ("b", 1), ("a", 0)])
        self.assertEqual(facts[0]["dependencies"], [{"role": "condition", "fact": 2}, {"role": "then", "fact": 3}])
        self.assertEqual(facts[2]["dependencies"], [{"role": "previous sample", "fact": 4}])
        self.assertEqual((facts[-1]["at"], facts[-1]["origin"]), ("4:7", "no prior tick"))
        defined = explain(node, rows, "y", 2)["facts"]
        self.assertEqual((defined[-1]["label"], defined[-1]["tick"], defined[-1]["value"]), ("x", 0, 4))

    def test_why_excludes_both_branches_of_unknown_condition(self):
        node = compile_node(program("a=if pre flag then x else y;", inputs="x,y:int; flag:bool"))
        facts = explain(node, [{"x": 7, "y": 8, "flag": True}], "a", 0)["facts"]
        self.assertEqual(len(facts), 2)
        self.assertEqual(facts[0]["dependencies"], [{"role": "condition", "fact": 2}])
        self.assertEqual(facts[1]["operation"], "pre")
        self.assertEqual(facts[1]["origin"], "no prior tick")

    def test_why_compound_delay_uses_prior_condition(self):
        node = compile_node(program("a=0 -> pre (if flag then x else 2*x);", inputs="x:int; flag:bool"))
        rows = [{"x": 3, "flag": False}, {"x": 20, "flag": True}]
        facts = explain(node, rows, "a", 1)["facts"]
        self.assertEqual(facts[0]["value"], 6)
        self.assertTrue(any(f["operation"] == "if" and f["tick"] == 0 and
                            [e["role"] for e in f["dependencies"]] == ["condition", "else"] for f in facts))
        self.assertEqual([(f["label"], f["value"]) for f in facts if f["operation"] == "input"], [("flag", False), ("x", 3)])

    def test_why_shared_facts_and_long_feedback(self):
        node = compile_node(program("a = x*x + x;", inputs="x:int"))
        facts = explain(node, [{"x": 5}], "a", 0)["facts"]
        x, = [fact for fact in facts if fact["label"] == "x"]
        refs = [d for f in facts for d in f["dependencies"] if d["fact"] == x["id"]]
        self.assertEqual(len(refs), 3)
        node = compile_node(program("a=0 -> pre a + 1;"))
        facts = explain(node, ({} for _ in range(1101)), "a", 1100)["facts"]
        self.assertEqual(facts[0]["value"], 1100)
        self.assertTrue(any(f["tick"] == 0 and f["operation"] == "literal" and f["value"] == 0 for f in facts))

    def test_why_public_cli_and_errors(self):
        args = [sys.executable, str(ROOT / "clock.py"), "why", "examples/chain.lus",
                "--inputs", "examples/chain.json", "--stream", "y"]
        result = subprocess.run(args + ["--at", "1", "--json"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["facts"][0]["value"], {"undefined": ["4:7"]})
        for extra in [["--at", "4"], ["--at", "-1"], ["--at", "1", "--stream", "z"]]:
            with self.subTest(extra=extra):
                result = subprocess.run(args + extra, cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout.strip())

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
