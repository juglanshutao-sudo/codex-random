import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

import knot

ROOT = Path(__file__).resolve().parents[1]


def run(command):
    return subprocess.run([sys.executable, "-B", str(ROOT/"knot.py"), *command],
                          cwd=ROOT, capture_output=True, text=True)


class Examples(unittest.TestCase):
    def test_classifications(self):
        for case, label, count in [("forced", "constructive", 1), ("choice", "multiple", 2),
                                   ("paradox", "inconsistent", 0), ("tautology", "unique_suspended", 1)]:
            with self.subTest(case=case):
                res = run([f"examples/{case}.knot", "--json"])
                self.assertEqual(res.returncode, 0, res.stderr)
                data = json.loads(res.stdout)
                self.assertEqual((data["classification"], data["models"]["count"]), (label, count))

    def test_recovery(self):
        bad = run(["examples/switch.knot", "-i", "seed=2"])
        self.assertEqual(bad.returncode, 2)
        self.assertIn("seed=2", bad.stderr)
        good = run(["examples/switch.knot", "-i", "seed=1", "--json"])
        data = json.loads(good.stdout)
        self.assertEqual([r[0]["wire"] for r in data["rounds"]], ["latch", "lamp", "mirror"])
        self.assertIn("seed=1", data["rounds"][0][0]["reason"])

    def test_parser_rejects(self):
        for line in ("x = foo", "x = 2", "x = 10", "x = NOT", "x = (0",
                     "x = 0;1", "input x\nx = 1", "x = 0 1", "or = 0"):
            with self.subTest(line=line), self.assertRaises(knot.CircuitError):
                knot.read_circuit(line)
        eq = knot.read_circuit("a = 1 or 0 and 0\nb = not 0 and 0")
        self.assertEqual(knot.analysis(eq, {})["values"], {"a": 1, "b": 0})

    def test_active_graph(self):
        eq = knot.read_circuit("p=q\nq=p\ns=s\nout=(s AND 0) OR p")
        r = knot.analysis(eq, {})
        self.assertEqual(r["feedback_components"], [["p","q"], ["s"]])
        self.assertEqual(r["paths_to_feedback"]["out"], ["out", "p"])
        self.assertEqual(r["blockers"]["out"], ["p"])

    def test_resource_limits(self):
        eq = knot.read_circuit("x=x\ny=y")
        self.assertEqual(knot.analysis(eq, {}, 1)["classification"], "unclassified")
        self.assertEqual(knot.analysis(eq, {}, 2)["models"]["count"], 4)
        eq = knot.read_circuit("\n".join(f"x{i}=1" for i in range(128)))
        self.assertEqual(knot.analysis(eq, {})["classification"], "constructive")
        with self.assertRaises(knot.CircuitError):
            knot.read_circuit("\n".join(f"x{i}=1" for i in range(129)))
        with self.assertRaises(knot.CircuitError):
            knot.read_circuit("x="+"not "*101+"0")


OPS = {"AND": lambda a, b: a & b, "OR": lambda a, b: a | b,
       "NOT": lambda a: 1-a, "ID": lambda a: a}


class RandomOracle(unittest.TestCase):
    def test_160_circuits_two_inputs(self):
        # Oracle is generated from a separate gate tuple representation.
        rng = random.Random(27717)
        for _ in range(160):
            names = [f"w{i}" for i in range(rng.randint(1, 6))]
            gates, lines = {}, ["input i"]
            for name in names:
                op = rng.choice(list(OPS))
                args = rng.choices(names + ["i", "0", "1"], k=2 if op in ("AND", "OR") else 1)
                gates[name] = (OPS[op], args)
                rhs = (" "+op+" ").join(args)
                lines.append(f"{name} = " + ("NOT " if op == "NOT" else "") + rhs)
            circ = knot.read_circuit("\n".join(lines))
            for inp in (0, 1):
                r = knot.analysis(circ, {"i": inp})
                given = {"0": 0, "1": 1, "i": inp}
                models = []
                for bits in itertools.product((0, 1), repeat=len(names)):
                    assign = dict(zip(names, bits))
                    state = given | assign
                    if all(state[n] == fn(*(state[a] for a in args)) for n,(fn,args) in gates.items()):
                        models.append(assign)
                self.assertEqual(r["models"]["count"], len(models))
                self.assertEqual(r["models"]["witnesses"], models[:3])
                for m in models:
                    self.assertTrue(all(bit is None or bit == m[n] for n,bit in r["values"].items()))
                # Fair shuffled immediate updates; ternary rules via Cartesian sets.
                vals = {n: {v} for n,v in given.items()} | {n: {0, 1} for n in names}
                work = list(names)
                while True:
                    before = vals.copy()
                    rng.shuffle(work)
                    for n in work:
                        fn, args = gates[n]
                        vals[n] = {fn(*bits) for bits in itertools.product(*(vals[a] for a in args))}
                    if before == vals:
                        break
                self.assertEqual({n: next(iter(vals[n])) if len(vals[n]) == 1 else None for n in names}, r["values"])
