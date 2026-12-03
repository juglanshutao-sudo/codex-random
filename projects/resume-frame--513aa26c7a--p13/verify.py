"""Rebuild the finite grammar and compare the two interpreters on every member."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from machine import Machine
from reference import outcome
from syntax import read, validate

HERE = Path(__file__).resolve().parent
CLI = HERE / "resume_frame.py"


def num(n):
    return {"int": n}


def op(name):
    return {"perform": [name, num(1)]}


def add(x, y):
    return {"add": [x, y]}


def resume(x):
    return {"resume": ["k", x]}


def handler(body, clauses, ret=None):
    return {"handle": {"body": body, "ops": {name: ["p", "k", term] for name, term in clauses.items()},
                       "return": ["x", ret if ret is not None else {"var": "x"}]}}


def cases():
    atoms = [num(-1), op("ask"), op("tick")]
    bodies = atoms + [add(a, b) for a, b in product(atoms, repeat=2)]
    actions = {
        "answer": resume(num(4)), "arg": resume({"var": "p"}), "abort": num(-2),
        "post": add(resume(num(3)), num(2)), "twice": add(resume(num(1)), resume(num(2))),
        "forward": op("ask"),
    }
    options = {"empty": {}}
    for name, term in actions.items():
        for which in ("ask", "tick"):
            options[f"{which}.{name}"] = {which: term}
    for index, body in enumerate(bodies):
        for (inner, inner_ops), (outer, outer_ops) in product(options.items(), repeat=2):
            term = handler(handler(body, inner_ops, add({"var": "x"}, num(1))), outer_ops)
            yield f"b{index}/{inner}/{outer}", term


def compact(result):
    if "value" in result:
        return {"value": result["value"]}
    return {k: result["error"][k] for k in ("kind", "path")}


def compare(destination=None):
    count = Counter()
    for label, program in cases():
        validate(program)
        observed, expected = compact(Machine().run(program)), outcome(program)
        if observed != expected:
            raise AssertionError((label, program, observed, expected))
        count[observed.get("kind", "integer")] += 1
        if destination:
            row = {"case": label, "machine": observed, "reference": expected}
            destination.write(json.dumps(row, separators=(",", ":")) + "\n")
    return dict(count)


class Checks(unittest.TestCase):
    def test_hand_worked(self):
        for name, value in (("two-asks", 8), ("forward", 107), ("recover", 10), ("abort", 404)):
            program = read(HERE / "examples" / f"{name}.json")
            self.assertEqual(compact(Machine().run(program)), {"value": value})
            self.assertEqual(outcome(program), {"value": value})

    def test_forward_capture(self):
        result = Machine().run(read(HERE / "examples/forward.json"))
        caught, restored, tick, tick_restored, inner, tick_done, outer, ask_done = result["trace"]
        self.assertEqual([f["kind"] for f in caught["captured"]], ["handler", "handler", "add-left"])
        for take, put in [(caught, restored), (tick, tick_restored)]:
            self.assertEqual([f["id"] for f in take["captured"]], put["restored"])
        self.assertEqual(tick["handler"], caught["captured"][1]["id"])
        self.assertEqual([e["event"] for e in [inner, tick_done, outer, ask_done]], ["return", "resume-return"]*2)
        self.assertEqual([e["value"] for e in [inner, tick_done, outer, ask_done]], [6, 7, 7, 107])

    def test_reuse_and_no_handler(self):
        program = read(HERE / "examples/reuse.json")
        for expr, expected in [(program, {"kind":"used-handle", "path":"/handle/ops/ask/2/add/1"}),
                               (op("ask"), {"kind":"unhandled-effect", "path":""}),
                               (resume(num(1)), {"kind":"unbound-handle", "path":""}),
                               ({"var":"z"}, {"kind":"unbound-variable", "path":""})]:
            self.assertEqual(compact(Machine().run(expr)), expected)
            self.assertEqual(outcome(expr), expected)

    def test_lexical_scope_and_nearest_handler(self):
        # The clause reads the enclosing x=6, while the body shadows x with 22.
        body = {"let":["x", num(22), op("get")]}
        term = {"let":["x", num(6), handler(handler(body, {"get": resume({"var":"x"})}), {"get": num(9)})]}
        self.assertEqual(compact(Machine().run(term)), {"value":6})
        self.assertEqual(outcome(term), {"value":6})

    def test_clause_runs_outside_its_delimiter(self):
        term = handler(handler(op("ask"), {"ask": op("ask")}), {"ask": num(9)})
        self.assertEqual(compact(Machine().run(term)), {"value":9})
        self.assertEqual(outcome(term), {"value":9})

    def test_escaped_path_and_limit(self):
        term = handler(op("a/b~"), {"a/b~": {"var":"missing"}})
        self.assertEqual(outcome(term), {"kind":"unbound-variable","path":"/handle/ops/a~1b~0/2"})
        self.assertEqual(compact(Machine().run(term)), outcome(term))
        self.assertEqual(Machine().run(term, limit=1)["error"]["kind"], "step-limit")

    def test_cli_roundtrip(self):
        def call(*args):
            return subprocess.run([sys.executable, CLI, *args], text=True, capture_output=True)
        with tempfile.TemporaryDirectory() as tmp:
            archive, invalid = Path(tmp)/"save.json", Path(tmp)/"invalid.json"
            for name, code in [("forward", 0), ("reuse", 1)]:
                performed = call("run", HERE/"examples"/f"{name}.json", "--export", archive)
                self.assertEqual(performed.returncode, code, performed.stderr)
                reopened = call("replay", archive)
                self.assertEqual(reopened.returncode, 0, reopened.stderr)
                changed = read(archive)
                changed["result"]["steps"] += 1
                archive.write_text(json.dumps(changed))
                self.assertEqual(call("replay", archive).returncode, 2)
            invalid.write_text('{"add":[{"int":true},{"int":2}]}')
            bad = call("run", invalid)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(json.loads(bad.stderr)["error"]["path"], "/add/0/int")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, help="write both observations per generated case")
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
    if not result.wasSuccessful():
        sys.exit(1)
    if args.rows:
        with args.rows.open("w", encoding="utf-8") as stream:
            totals = compare(stream)
    else:
        totals = compare()
    print(json.dumps({"programs":sum(totals.values()), "outcomes":totals, "disagreements":0}))
