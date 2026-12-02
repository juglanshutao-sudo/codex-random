"""Reverse lowering regressions with simultaneous-copy and arithmetic oracles."""
import copy
import io
import itertools
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from compiler import build
from forge import main
from lowering import lower, mutable_name, schedule
from runtime import mutable_run, ssa_run
from test_forge import fixture


class CopyScheduler(unittest.TestCase):
    def test_all_four_destination_maps(self):
        regs = ("a", "b", "c", "d")
        before = dict(zip((*regs, "external"), (2, 5, 7, 11, 23)))
        cases = 0
        for sources in itertools.product((*regs, "external", 0), repeat=4):
            copies = dict(zip(regs, sources))
            snapshot = {d: before.get(s, s) for d, s in copies.items()}
            state = before.copy()
            for dest, op, src in schedule(copies, set(before)):
                self.assertEqual(op, "mov")
                state[dest] = state[src] if isinstance(src, str) else src
            self.assertEqual({k: state[k] for k in regs}, snapshot, copies)
            cases += 1
        self.assertEqual(cases, 1296)

    def test_two_cycles_need_two_saves_and_avoid_name_collision(self):
        copies = dict(a="b", b="a", c="d", d="c")
        moves = schedule(copies, set(copies) | {"__phi_tmp"})
        self.assertEqual(len(moves), 6)
        self.assertEqual({dest for dest, _, _ in moves} - set(copies), {"__phi_tmp_1", "__phi_tmp_2"})

    def test_register_encoding_distinguishes_names(self):
        regs = ["x.0", "x.00", "x__0.0", "n.17", "n__17.00"]
        self.assertEqual(len({mutable_name(r) for r in regs}), len(regs))


class Destruction(unittest.TestCase):
    def assert_equivalent(self, s, result, split, args, oracle):
        v_ssa, path_ssa = ssa_run(s, args, 100)
        v_mut, path_mut = mutable_run(result, args, 200)
        self.assertEqual(v_ssa, oracle)
        self.assertEqual(v_mut, oracle)
        self.assertEqual([b for b in path_mut if b not in split], path_ssa)

    def test_irreducible_graph_all_six_critical_edges(self):
        source = fixture("two_entries")
        s = build(source)
        result, plan = lower(s)
        split = {step["block"] for step in plan if step["placement"] == "split_edge"}
        self.assertEqual(len(split), 6)
        for gate, n in itertools.product((0, 1), range(-2, 16)):
            v, at_a = 1, bool(gate)
            for _ in range(max(1, n)):
                v = v + 2 if at_a else v * 3
                at_a = not at_a
            self.assert_equivalent(s, result, split, [gate, n], v)
            self.assertEqual(mutable_run(source, [gate, n], 100)[0], v)

    def test_critical_cycle_split_is_edge_local(self):
        s = fixture("critical_swap.ssa")
        # Occupy the first generated block name, which must remain visible in traces.
        s["blocks"]["edge_head_to_head"] = s["blocks"].pop("done")
        s["blocks"]["head"]["term"][3] = "edge_head_to_head"
        original = copy.deepcopy(s)
        result, plan = lower(s)
        self.assertEqual(s, original)
        step, = (item for item in plan if item["placement"] == "split_edge")
        self.assertEqual(step["block"], "edge_head_to_head_1")
        self.assertEqual(step["edge"], ["head", "head"])
        self.assertIn(["__phi_tmp", "mov", "a__1"], step["scheduled"])
        for a, b, n in itertools.product(range(-2, 3), range(-2, 3), range(-2, 8)):
            oracle = b*100+a if max(n, 0) % 2 else a*100+b
            self.assert_equivalent(s, result, {step["block"]}, [a, b, n], oracle)

    def test_successor_entry_and_noop_copies(self):
        s = {"kind": "ssa", "entry": "choice", "params": ["p.0"], "blocks": {
            "choice": {"phi": {}, "code": [], "term": ["br", "p.0", "yes", "no"]},
            "yes": {"phi": {"x.0": {"choice": 7}}, "code": [["y.0", "add", "x.0", 1]], "term": ["ret", "y.0"]},
            "no": {"phi": {}, "code": [], "term": ["ret", 2]}}}
        result, plan = lower(s)
        self.assertEqual(plan[0]["placement"], "successor_start")
        self.assertEqual(result["blocks"]["yes"]["code"][0], ["x__0", "mov", 7])
        self.assert_equivalent(s, result, set(), [1], 8)
        self.assert_equivalent(s, result, set(), [0], 2)
        self.assertEqual(schedule({"x": "x"}, {"x"}), [])

    def test_public_roundtrip(self):
        with tempfile.TemporaryDirectory() as working:
            src = Path(__file__).parent / "examples/critical_swap.ssa.json"
            lowered = Path(working, "ordinary.json")
            with lowered.open("w") as out, redirect_stdout(out):
                self.assertEqual(main(["lower", str(src)]), 0)
            data = json.loads(lowered.read_text())
            self.assertTrue(all("phi" not in b for b in data["blocks"].values()))
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["compare", str(lowered), "4", "9", "3"]), 0)
            self.assertEqual(json.loads(out.getvalue())["source_return"], 904)
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["lower-check", str(src), "4", "9", "3", "--trace", "--fuel", "6"]), 0)
            report = json.loads(out.getvalue())
            self.assertEqual((report["ssa_visits"], report["lowered_visits"]), (6, 9))
