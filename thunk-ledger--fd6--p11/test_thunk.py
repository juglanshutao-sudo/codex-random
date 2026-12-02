import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from language import SourceError, parse
from machine import Machine

ROOT = Path(__file__).resolve().parent


def fixture(name):
    return (ROOT / "examples" / (name + ".tl")).read_text()


def evaluate(source, mode="need", budget=10000, trace_limit=2000):
    return Machine(mode, budget, trace_limit).run(parse(source))


class LedgerTests(unittest.TestCase):
    def test_diamond(self):
        for mode, starts, forces, hits, work in [("need", 1, 2, 1, 1), ("name", 4, 4, 0, 4)]:
            run = evaluate(fixture("diamond"), mode)
            self.assertEqual(run["result"], 44)
            leaf, *_, x = run["cells"]
            self.assertEqual((leaf["evaluations"], leaf["forces"], leaf["hits"]), (starts, forces, hits))
            self.assertEqual(x["evaluations"], 1 if mode == "need" else 2)
            self.assertEqual(run["probes"], {"leaf-work": work})

    def test_lexical_capture_and_shadow(self):
        for mode in ("name", "need"):
            self.assertEqual(evaluate(fixture("caller-and-closure"), mode)["result"], 34)
            self.assertEqual(evaluate("(((fn x (fn x x)) 9) 13)", mode)["result"], 13)
            self.assertEqual(evaluate("(letrec ((a b) (b 99)) a)", mode)["result"], 99)

    def test_unused_and_conditional(self):
        for mode in ("name", "need"):
            run = evaluate(fixture("discard"), mode)
            self.assertEqual(run["result"], 42)
            self.assertEqual(run["probes"], {})
            self.assertEqual(run["cells"][0]["forces"], 0)
            self.assertEqual(evaluate("(if0 -2 (// 2 0) 8)", mode)["result"], 8)

    def test_cycles(self):
        for mode in ("need", "name"):
            for src, path, witness in [(fixture("mutual-cycle"), [0, 1, 2], [1, 2, 1]),
                                       ("(letrec ((x x)) x)", [0], [0, 0])]:
                run = evaluate(src, mode)
                self.assertEqual(run["status"], "cycle")
                self.assertEqual(run["error"]["witness"], witness)
                self.assertEqual([d["cell"] for d in run["error"]["path"]], path)
                cycle_cell = run["cells"][witness[0]]
                self.assertEqual(cycle_cell["forces"], cycle_cell["evaluations"] + 1)

    def test_budget_is_distinct_and_exact(self):
        for mode in ("need", "name"):
            run = evaluate(fixture("forever"), mode, 201)
            self.assertEqual((run["status"], run["steps"]), ("budget", 201))
            self.assertNotIn("witness", run["error"])
            steps = evaluate(fixture("countdown"), mode)["steps"]
            self.assertEqual(evaluate(fixture("countdown"), mode, steps)["result"], 36)
            self.assertEqual(evaluate(fixture("countdown"), mode, steps - 1)["status"], "budget")
            self.assertEqual(evaluate("1", mode, 0)["steps"], 0)

    def test_explicit_machine_depth(self):
        src = "(letrec ((f (fn n (if0 n 0 (+ 1 (f (- n 1))))))) (f 2000))"
        run = evaluate(src, budget=100000, trace_limit=0)
        self.assertEqual(run["result"], 2000)
        self.assertGreater(run["omitted_events"], 2000)

    def test_function_result_and_runtime_diagnostics(self):
        self.assertEqual(evaluate("(fn x x)")["result"], {"type": "function", "parameter": "x", "site": (1, 1)})
        for source, kind in [("(4 3)", "type"), ("(+ (fn x x) 0)", "type"),
                             ("(if0 (fn x x) 0 1)", "type"), ("(// 9 0)", "arithmetic"),
                             (f"(* {1 << 3000} {1 << 3000})", "resource")]:
            self.assertEqual(evaluate(source)["status"], kind)
        self.assertEqual(evaluate("(// -7 3)")["result"], -3)

    def test_checked_reader(self):
        for source in ["", "()", "(+ 1)", "(fn x y)", "(fn + 1)", "(letrec ((x 1) (x 2)) x)",
                       "(if0 0 1 y)", "(letrec () 1)", "(letrec (1) 1)", "1 2", "(+ 1 2", ")", "1.2",
                       "(" * 1000 + ")" * 1000, str(1 << 4096), " " * 131073]:
            with self.subTest(source=source[:30]), self.assertRaises(SourceError):
                parse(source)
        with self.assertRaises(SourceError) as caught:
            parse("; note\n(+ 1\n  bad)")
        self.assertEqual(caught.exception.site, (3, 3))

    def test_force_site_and_parent_links(self):
        run = evaluate(fixture("diamond"))
        forces = [row for row in run["trace"] if row["event"] == "force"]
        self.assertEqual([(row["site"], row["state"]) for row in forces if row["cell"] == 0],
                         [((3, 19), "suspended"), ((4, 20), "evaluated")])
        ids = {event["demand"]: event for event in forces}
        first = next(event for event in forces if event["cell"] == 0)
        chain = []
        while first:
            chain.append(run["cells"][first["cell"]]["name"])
            first = ids.get(first["active"])
        self.assertEqual(chain, ["leaf", "left", "x"])
        small = evaluate(fixture("diamond"), trace_limit=2)
        self.assertEqual(small["trace"], run["trace"][:2])
        self.assertEqual(small["omitted_events"], len(run["trace"]) - 2)
        self.assertEqual(small["cells"], run["cells"])

    def test_constructive_integer_oracle(self):
        # Build expressions AND their mathematical values, independent of machine execution.
        rng = random.Random(419)

        def gen(depth, env):
            if depth == 0:
                if env and rng.randrange(2):
                    ident = rng.choice(list(env))
                    return ident, env[ident]
                value = rng.randint(-5, 7)
                return str(value), value
            op = rng.choice(["+", "-", "*", "call", "if0"])
            left, lv = gen(depth - 1, env)
            if op == "call":
                key = rng.choice("abc")
                body, result = gen(depth - 1, {**env, key: lv})
                return f"((fn {key} {body}) {left})", result
            right, rv = gen(depth - 1, env)
            if op == "if0":
                other, ov = gen(depth - 1, env)
                return f"(if0 {left} {right} {other})", rv if lv == 0 else ov
            return f"({op} {left} {right})", {"+": lv + rv, "-": lv - rv, "*": lv * rv}[op]

        for _ in range(100):
            source, answer = gen(4, {})
            for mode in ("need", "name"):
                self.assertEqual(evaluate(source, mode)["result"], answer, source)

    def test_cli_contract(self):
        for file, expected in [("diamond", 0), ("discard", 0), ("countdown", 0), ("caller-and-closure", 0),
                               ("mutual-cycle", 1), ("forever", 1)]:
            call = subprocess.run([sys.executable, str(ROOT / "thunk.py"), "--json", "--budget", "4000",
                                   "--trace-limit", "2", str(ROOT / "examples" / (file + ".tl"))], capture_output=True)
            self.assertEqual(call.returncode, expected)
            doc = json.loads(call.stdout)
            self.assertEqual([r["strategy"] for r in doc["runs"]], ["need", "name"])
        call = subprocess.run([sys.executable, str(ROOT / "thunk.py"), "--json"], input=b"(bad x)", capture_output=True)
        self.assertEqual(call.returncode, 2)
        self.assertEqual(json.loads(call.stdout)["error"]["kind"], "source")


if __name__ == "__main__":
    unittest.main()
