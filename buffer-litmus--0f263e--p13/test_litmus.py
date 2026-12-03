from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model import compile_program, edges, explore, replay, start

BASE = Path(__file__).resolve().parent


def load(name):
    return json.loads((BASE / "examples" / (name + ".json")).read_text())


def receipt(doc, model, actions, outcome):
    return {"format": "buffer-litmus/1", "program": doc, "model": model,
            "steps": actions, "outcome": outcome}


class MemoryTests(unittest.TestCase):
    def test_sb_independent_partial_order_oracle(self):
        for name, fences in [("sb", ()), ("sb-one-fence", ("xa",)), ("sb-fenced", ("xa", "yb"))]:
            p = compile_program(load(name))
            for m in ("SC", "TSO"):
                edges = ("xa", "yb") if m == "SC" else fences
                expected = {(int(order.index("y") < order.index("a")),
                             int(order.index("x") < order.index("b")))
                            for order in permutations("xayb")
                            if all(order.index(a) < order.index(b) for a, b in edges)}
                found = explore(p, m, 1000)
                self.assertTrue(found.complete)
                self.assertEqual(set(found.outcomes), expected)

    def test_message_passing(self):
        p = compile_program(load("mp"))
        for m in ("SC", "TSO"):
            self.assertEqual(set(explore(p, m, 1000).outcomes), {(0, 0), (0, 42), (1, 42)})

    def test_newest_forward_and_fifo_publication(self):
        doc = load("forward")
        steps = [["issue", 0]] * 4 + [["flush", 0]] * 3
        frames = replay(receipt(doc, "TSO", steps, {"T0.latest": 9}))
        self.assertIn("own buffer", frames[4]["effect"])
        self.assertEqual(frames[4]["memory"], {"x": 0, "y": 0})
        self.assertEqual([f["memory"]["x"] for f in frames[5:]], [7, 9, 9])
        self.assertEqual(frames[-1]["memory"]["y"], 2)

    def test_fence_waits_on_own_queue_only(self):
        p = compile_program({"memory": {"x": 0},
                             "threads": [[["write", "x", 1], ["fence"]], [["fence"]]]})
        s = next(child for action, child, _ in edges(p, "TSO", start(p)) if action == ("issue", 0))
        self.assertEqual({a for a, _, _ in edges(p, "TSO", s)}, {("flush", 0), ("issue", 1)})

    def test_all_witnesses_replay_and_tampering_rejected(self):
        doc = load("sb")
        p = compile_program(doc)
        for model in ("SC", "TSO"):
            search = explore(p, model, 200)
            for outcome in search.outcomes:
                r = receipt(doc, model, search.path(outcome), dict(zip(p.registers, outcome)))
                frames = replay(r)
                self.assertEqual(len(frames)-1, 4 if model == "SC" else 6)
                for broken in (dict(r, steps=r["steps"][:-1]), dict(r, outcome={"T0.rax": -99, "T1.rax": 0}),
                               dict(r, steps=[["flush", 0]] + r["steps"])):
                    with self.assertRaises(ValueError):
                        replay(broken)

    def test_bound_cut_exact_and_oversized(self):
        p = compile_program(load("sb"))
        full = explore(p, "TSO", 100)
        self.assertTrue(explore(p, "TSO", len(full.parents)).complete)
        self.assertFalse(explore(p, "TSO", len(full.parents) - 1).complete)
        small = explore(p, "TSO", 1)
        self.assertEqual((small.complete, small.outcomes, len(small.parents)), (False, {}, 1))

    def test_malformed_and_empty_threads(self):
        for d in (None, {"memory": {"x": True}, "threads": [[]]},
                  {"memory": {}, "threads": [[["read", "unknown", "r"]]]}):
            with self.assertRaises(ValueError):
                compile_program(d)
        p = compile_program({"memory": {}, "threads": [[]]})
        self.assertEqual(explore(p, "TSO", 1).path(()), [])

    def test_public_cli(self):
        def run(*args):
            return subprocess.run([sys.executable, str(BASE / "litmus.py"), *map(str, args)],
                                  capture_output=True, text=True)
        sb = BASE / "examples/sb.json"
        query = '{"T0.rax":0,"T1.rax":0}'
        self.assertFalse(json.loads(run("compare", sb, "--limit", 1, "--json").stdout)["TSO"]["complete"])
        self.assertIn("unknown", run("witness", sb, "TSO", "--pick", query, "--limit", 1).stderr)
        self.assertIn("unreachable", run("witness", sb, "SC", "--pick", query).stderr)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "receipt.json"
            witness = run("witness", sb, "TSO", "--pick", query)
            self.assertEqual(witness.returncode, 0)
            path.write_text(witness.stdout)
            self.assertEqual(json.loads(run("replay", path, "--json").stdout)[-1]["registers"],
                             json.loads(query))


if __name__ == "__main__":
    unittest.main()
