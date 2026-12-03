import copy
import json
from pathlib import Path
import random
import tempfile
import unittest
from itertools import product

import crossing
from test_crossing import ROOT, cli


def sample(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


def oracle(raw):
    """Independent two-phase ordinary Büchi reduction, using transitive closure."""
    left, right = raw["left"], raw["right"]
    starts = {(l, r, 0) for l, r in product(left["initial"], right["initial"])}
    next_states = {}
    for l, r, phase in product(left["states"], right["states"], (0, 1)):
        next_phase = phase
        if phase == 0 and l in left["accepting"]:
            next_phase = 1
        if phase == 1 and r in right["accepting"]:
            next_phase = 0
        next_states[l, r, phase] = {
            (t, u, next_phase) for s, a, t in left["transitions"] if s == l
            for q, b, u in right["transitions"] if q == r and a == b
        }
    # Positive-length closure is essential for singleton states without self-loops.
    for intermediate in next_states:
        for destinations in next_states.values():
            if intermediate in destinations:
                destinations.update(next_states[intermediate])
    reached = starts.union(*(next_states[x] for x in starts))
    return any(phase == 1 and r in right["accepting"] and (l,r,phase) in next_states[l,r,phase]
               for l,r,phase in reached)


def verify_in_test(raw, certificate):
    """Check actual input transitions directly. Treat characters of a label as atomic."""
    prefix, loop = certificate["prefix"], certificate["loop"]
    if not loop["symbols"]:
        return False
    for side in ("left", "right"):
        table = raw[side]
        if prefix[side][0] not in table["initial"]:
            return False
        if prefix[side][-1] != loop[side][0] or loop[side][0] != loop[side][-1]:
            return False
        if not set(loop[side][:-1]) & set(table["accepting"]):
            return False
        for seg in (prefix, loop):
            if len(seg[side]) != 1 + len(seg["symbols"]):
                return False
            for edge in zip(seg[side], seg["symbols"], seg[side][1:]):
                if list(edge) not in table["transitions"]:
                    return False
    return True


class Certificates(unittest.TestCase):
    def test_hand_examples_replay(self):
        raw = sample("alternating")
        report = crossing.solve(crossing.parse(raw))
        self.assertTrue(verify_in_test(raw, report["witness"]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "result.json"
            path.write_text(json.dumps(report))
            result = cli("replay", "examples/alternating.json", str(path), "--cycles", "2")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("loop 2", result.stdout)
            self.assertIn("seen-a", result.stdout)
            self.assertIn("seen-b", result.stdout)

    def test_modified_certificate_rejected(self):
        raw = sample("alternating")
        problem = crossing.parse(raw)
        witness = crossing.solve(problem)["witness"]
        for case in ("label", "splice", "empty", "projection"):
            bad = copy.deepcopy(witness)
            if case == "label":
                bad["loop"]["symbols"][0] = "bad"
            elif case == "splice":
                bad["prefix"]["left"][-1] = "start"
            elif case == "empty":
                bad["loop"]["symbols"].clear()
            else:
                bad["loop"]["right"][1] = "start"
            with self.subTest(case=case), self.assertRaises(ValueError):
                crossing.verify(problem, bad)

    def test_branching_loop_revisits_hub(self):
        edges = [["hub","one","L"], ["hub","two","R"], ["L","back","hub"], ["R","back","hub"]]
        def side(mark):
            return dict(states=["hub","L","R"], initial=["hub"], accepting=[mark], transitions=edges)
        raw = dict(alphabet=["one","two","back"], left=side("L"), right=side("R"))
        witness = crossing.solve(crossing.parse(raw))["witness"]
        self.assertTrue(verify_in_test(raw, witness))
        self.assertGreaterEqual(witness["loop"]["left"][:-1].count("hub"), 2)

    def test_empty_initials_and_empty_alphabet(self):
        for field in ("initial", "alphabet"):
            raw = sample("alternating")
            if field == "initial":
                raw["left"]["initial"] = []
            else:
                raw["alphabet"] = []
                for side in ("left","right"):
                    raw[side]["transitions"] = []
            self.assertEqual(crossing.solve(crossing.parse(raw))["verdict"], "empty")

    def test_seeded_phase_product_differential(self):
        rng = random.Random(20261202)
        for case in range(500):
            def side():
                states = [str(i) for i in range(rng.randint(1, 3))]
                return dict(states=states, initial=[s for s in states if rng.random() < .65],
                            accepting=[s for s in states if rng.random() < .5],
                            transitions=[[s,a,t] for s,a,t in product(states, ["a","b"], states)
                                         if rng.random() < .34])
            raw = {"alphabet": ["a","b"], "left": side(), "right": side()}
            with self.subTest(case=case):
                answer = crossing.solve(crossing.parse(raw))
                self.assertEqual(answer["verdict"] == "nonempty", oracle(raw))
                if answer["verdict"] == "nonempty":
                    self.assertTrue(verify_in_test(raw, answer["witness"]))

    def test_long_chain(self):
        states = [str(n) for n in range(1600)]
        machine = dict(states=states, initial=states[:1], accepting=states[-1:],
                       transitions=[[a,"next",b] for a,b in zip(states, states[1:] + states[-1:])])
        raw = dict(alphabet=["next"], left=machine, right=machine)
        answer = crossing.solve(crossing.parse(raw))
        self.assertEqual(len(answer["witness"]["prefix"]["symbols"]), 1599)
        self.assertTrue(verify_in_test(raw, answer["witness"]))

    def test_unreachable_acceptance_and_same_label_branch(self):
        states = ["start", "sink", "live", "unreachable"]
        transitions = [["start","tick","sink"], ["start","tick","live"],
                       ["live","tick","live"], ["unreachable","tick","unreachable"]]
        machine = dict(states=states, initial=["start"], accepting=["unreachable","live"], transitions=transitions)
        raw = dict(alphabet=["tick"], left=machine, right=copy.deepcopy(machine))
        report = crossing.solve(crossing.parse(raw))
        self.assertTrue(verify_in_test(raw, report["witness"]))
        raw["left"]["accepting"] = ["unreachable"]
        self.assertEqual(crossing.solve(crossing.parse(raw))["verdict"], "empty")

    def test_exhaustive_singleton_two_letter(self):
        variants = [
            dict(states=["s"], initial=["s"] if start else [], accepting=["s"] if mark else [],
                 transitions=[["s", letter, "s"] for enabled, letter in ((a,"a"),(b,"b")) if enabled])
            for start, mark, a, b in product((False, True), repeat=4)]
        for left, right in product(variants, repeat=2):
            raw = dict(alphabet=["a","b"], left=left, right=right)
            report = crossing.solve(crossing.parse(raw))
            self.assertEqual(report["verdict"] == "nonempty", oracle(raw))
            if report["verdict"] == "nonempty":
                self.assertTrue(verify_in_test(raw, report["witness"]))

    def test_invalid_transition(self):
        raw = sample("alternating")
        raw["left"]["transitions"].append(["start","a","absent"])
        with self.assertRaisesRegex(ValueError, r"left.transitions\[3\]"):
            crossing.parse(raw)
