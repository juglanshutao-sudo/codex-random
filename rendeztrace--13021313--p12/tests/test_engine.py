import copy
import itertools
import unittest
from pathlib import Path

from evidence.v0 import schedules
from language import Program, parse
from replay import replay
from search import explore

ROOT = Path(__file__).resolve().parents[1]


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.mixed = parse((ROOT / "examples/dispatch.rv").read_text())

    def test_competing_partners(self):
        report = explore(self.mixed)
        self.assertEqual((len(report["nodes"]), len(report["edges"])), (5, 4))
        for outcome, size in (("deadlock", 1), ("complete", 3)):
            self.assertEqual(len(replay(self.mixed, report["witnesses"][outcome])), size)

    def test_cutoff_edges_and_exact_limit(self):
        for limit in range(1, 6):
            report = explore(self.mixed, limit)
            self.assertEqual(len(report["nodes"]), limit)
            self.assertEqual(report["search"], "truncated" if limit < 5 else "exhaustive")
            self.assertEqual(report["omitted_edges"], sum(n["omitted_edges"] for n in report["nodes"]))
            self.assertTrue(all(n["status"] == "running" for n in report["nodes"] if n["omitted_edges"]))
        self.assertIsNone(explore(self.mixed, 1)["witnesses"]["deadlock"])
        self.assertIsNotNone(explore(self.mixed, 3)["witnesses"]["deadlock"])
        with self.assertRaises(ValueError):
            explore(self.mixed, 0)

    def test_convergent_schedules(self):
        report = explore(parse((ROOT / "examples/diamond.rv").read_text()))
        self.assertEqual((len(report["nodes"]), len(report["edges"])), (4, 4))
        self.assertEqual(sum(e["to"] == 3 for e in report["edges"]), 2)

    def test_language(self):
        a = parse("Idle: # comment\nA : !C   ?C")
        self.assertEqual(a.digest(), parse("Idle:\nA: !C ?C\n").digest())
        for script in ("# no declarations", "1Bad: !c", "A no colon", "A: c", "A: !",
                       "A: ?two-parts", "A:\nA: ?b"):
            with self.subTest(script=script), self.assertRaises(ValueError):
                parse(script)

    def test_initial_and_protocol_examples(self):
        for script, kind in [("Alone: !s ?s", "deadlock"), ("Idle:", "complete"),
                             ("A: !x\nB: ?X", "deadlock")]:
            program = parse(script)
            self.assertEqual(replay(program, explore(program, 1)["witnesses"][kind]), [])
        for filename, expected in [("dispatch-fixed.rv", "complete"), ("crossed.rv", "deadlock")]:
            report = explore(parse((ROOT / "examples" / filename).read_text()))
            self.assertEqual([k for k, v in report["witnesses"].items() if v is not None], [expected])

    def test_replay_rejects_tampering(self):
        original = explore(self.mixed)["witnesses"]["deadlock"]
        for patch in [{"outcome": "complete"}, {"pc": [True, 0, 1]}, {"pc": []},
                      {"events": {}}, {"events": [], "pc": [0, 0, 0]},
                      {"program": "f" * 64}, {"format": []}, {"extra": 1}]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                replay(self.mixed, {**original, **patch})
        for patch in [{"channel": "ready"}, {"send": "Display"}, {"receive": "Nobody"},
                      {"channel": []}, {"x": None}, {"receive": "Worker"}]:
            bad = copy.deepcopy(original)
            bad["events"][0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                replay(self.mixed, bad)

    def test_all_9261_small_protocols_against_schedule_oracle(self):
        alphabet = ("!x", "?x", "!y", "?y")
        sequences = [()] + [(a,) for a in alphabet] + list(itertools.product(alphabet, repeat=2))
        for code in itertools.product(sequences, repeat=3):
            program = Program(("A", "B", "C"), code)
            # Derive the entire labeled graph from every complete, unmerged history.
            expected_nodes = {(0, 0, 0)}
            expected_edges = set()
            minimum = {}
            for outcome, history in schedules(code):
                minimum[outcome] = min(minimum.get(outcome, len(history)), len(history))
                pc = [0, 0, 0]
                for a, b, channel in history:
                    before = tuple(pc)
                    pc[a] += 1
                    pc[b] += 1
                    expected_nodes.add(tuple(pc))
                    expected_edges.add((before, tuple(pc), program.names[a], program.names[b], channel))
            report = explore(program)
            nodes = [tuple(n["pc"]) for n in report["nodes"]]
            edges = {(nodes[e["from"]], nodes[e["to"]], e["send"], e["receive"], e["channel"])
                     for e in report["edges"]}
            self.assertEqual((set(nodes), edges), (expected_nodes, expected_edges), code)
            lengths = {k: len(replay(program, v)) for k, v in report["witnesses"].items() if v is not None}
            self.assertEqual(lengths, minimum, code)
