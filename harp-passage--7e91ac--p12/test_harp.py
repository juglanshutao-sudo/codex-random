import copy
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

import harp


def event(notes, slots=8, pins=None):
    return {"cue": "rehearsal", "notes": notes, "slots": slots, "pins": pins or {}}


def plan(*events, initial=None):
    return harp.compile_plan({"title": "Test", "initial": initial or {}, "events": list(events)})


def spell_number(text):
    return (int(text[-1]) + 1) * 12 + {"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}[text[0]] + {"b":-1,"":0,"#":1}[text[1:-1]]


class RehearsalTests(unittest.TestCase):
    def test_chromatic_cluster_and_octave_seam(self):
        result = plan(event(["C4","C#4","D4","Eb4","E4"]))
        row = result["events"][0]
        self.assertEqual(row["play"], ["B#3","C#4","D4","Eb4","Fb4"])
        self.assertEqual(len(set(s[:-1] for s in row["play"])), 5)
        self.assertEqual([spell_number(t) for t in row["play"]], list(range(60,65)))

    def test_irreducible_chord_witness(self):
        result = plan(event(["C#4","D4","Eb4","E4","F4"]))
        core = result["conflicting_conditions"]
        self.assertEqual(plan(event(core))["status"], "infeasible")
        for token in core:
            self.assertEqual(plan(event([x for x in core if x != token]))["status"], "ok")

    def test_pin_conflict_and_unison_octaves(self):
        self.assertEqual(plan(event(["D3","D5"], pins={"D":"#"}))["reason"], "chord")
        self.assertEqual(plan(event(["D3","D5"]))["notches"], 0)
        self.assertRaises(harp.InputError, plan, event(["C4","B#3"]))

    def test_simultaneous_feet_and_two_notches(self):
        self.assertEqual(plan(event(["D#3","F#3"], 1))["events"][0]["foot_steps"], [1,1])
        constrained = event([], 1, {"D":"#"})
        self.assertEqual(plan(constrained, initial={"D":"b"})["minimum_slots_here"], 2)

    def test_anticipation_survives_zero_window(self):
        # Tomorrow's pitch must be prepared during today's available rest.
        result = plan(event([], 1), event(["F#4"], 0))
        self.assertEqual(result["notches"], 1)
        self.assertEqual(result["events"][0]["moves"], ["F#"])
        self.assertEqual(result["events"][1]["moves"], [])

    def test_string_range(self):
        self.assertEqual(plan(event(["Eb1","F#7"]))["status"], "ok")
        self.assertRaises(harp.InputError, plan, event(["D1"]))
        self.assertRaises(harp.InputError, plan, event(["G7"]))

    def test_bounded_transition_kernel_against_full_pairs(self):
        rng = random.Random(6521)
        for cap in (0,1,2,4,8):
            prev = {s:(rng.randrange(10),rng.randrange(9)) for s in rng.sample(range(2187),55)}
            targets = {s:(rng.randrange(5),[]) for s in rng.sample(range(2187),49)}
            actual, back = harp.advance(prev, targets, cap)
            for t, (penalty, _) in targets.items():
                allowed = []
                for s, (n, p) in prev.items():
                    delta = [abs(i-j) for i,j in zip(harp.STATES[t],harp.STATES[s])]
                    if max(sum(delta[:3]), sum(delta[3:])) <= cap:
                        allowed.append((n+sum(delta), p+penalty,s))
                if allowed:
                    self.assertEqual((*actual[t],back[t]), min(allowed))
                else:
                    self.assertNotIn(t, actual)

    def test_reopen_edit_export_and_determinism(self):
        source = json.loads(Path("examples/quay.json").read_text())
        before = harp.compile_plan(source)
        data = copy.deepcopy(source)
        data["events"][4]["slots"] = 0
        self.assertEqual(harp.compile_plan(json.loads(json.dumps(data)))["status"], "ok")
        self.assertEqual(before, json.loads(Path("evidence/quay.json").read_text()))
        self.assertEqual(harp.chart(before)+"\n", Path("evidence/quay.txt").read_text())

    def test_accidentals_are_one_complete_token(self):
        for token in ("C♮#4", "♮D4", "E4♮", "F♮♮4", "D♯b4", "G4♭", "B##3"):
            with self.subTest(token=token), self.assertRaises(harp.InputError):
                harp.note(token)
        for source, expected in (("F♮4", "F4"), ("B♯3", "B#3"), ("C♭4", "Cb4")):
            self.assertEqual(harp.note(source), harp.note(expected))

    def test_ringing_attacks_then_releases_actual_octave_string(self):
        r = harp.compile_plan(json.loads(Path("examples/resonance.json").read_text()))
        rows = r["events"]
        self.assertEqual([row["play"] for row in rows], [["G3","B#3"],["C#4","D4"],["C4","E4"],["B3","D4"]])
        self.assertEqual([row["moves"] for row in rows], [["B#"],["C#"],["Cn"],["Bn"]])
        self.assertEqual(harp.chart(r)+"\n", Path("evidence/resonance.txt").read_text())
        self.assertEqual(r, json.loads(Path("evidence/resonance.json").read_text()))

    def test_cross_octave_resonance_remains_locked_at_rest(self):
        attack = dict(event(["D3"]), let_ring=[{"string":"D3","through":3}])
        r = plan(attack, event([]), event(["D#5"], pins={"D":"#"}))
        self.assertEqual((r["reason"],r["index"]),("chord",3))
        self.assertEqual(r["conflicting_conditions"], ["pin D#", "ring D3 (events 1–3)"])
        self.assertEqual(plan(attack,event([]),event(["D#5"]))["events"][2]["play"], ["Eb5"])

    def test_reattack_needs_another_physical_string(self):
        attack = dict(event(["D3"]), let_ring=[{"string":"D3","through":2}])
        failure = plan(attack,event(["D3"]))
        self.assertEqual(failure["conflicting_conditions"], ["D3","ring D3 (events 1–2)"])
        self.assertEqual(plan(attack,event(["D4"]))["status"], "ok")
        self.assertEqual(plan(attack,event([]),event(["D3"]))["status"], "ok")

    def test_concurrent_sounding_strings_with_different_release_points(self):
        a = dict(event(["C4","D3"]), let_ring=[{"string":"C4","through":2},{"string":"D3","through":3}])
        r = plan(a, event([]), event(["C#4","D#5"], pins={"C":"#"}))
        self.assertEqual(r["events"][2]["play"], ["C#4","Eb5"])
        self.assertEqual([len(row["ringing"]) for row in r["events"]], [2,2,1])

    def test_window_witness_protects_the_sounding_string(self):
        for key in ("ring-window","ring-conflict"):
            source = json.loads(Path(f"examples/{key}.json").read_text())
            result = harp.compile_plan(source)
            self.assertEqual(result, json.loads(Path(f"evidence/{key}.json").read_text()))
            self.assertIn("Let ring:", harp.chart(result))
        source = json.loads(Path("examples/ring-window.json").read_text())
        source["events"][1]["slots"] = 2
        row = harp.compile_plan(source)["events"][1]
        self.assertEqual((row["foot_steps"], row["moves"]), ([2,0], ["D#","C#"]))

    def test_invalid_ring_input(self):
        for value in (None, {}, [{"string":"D4","through":2}], [{"string":"C4","through":True}],
                      [{"string":"C4","through":3}], [{"string":"C4","through":1}],
                      [{"string":"C4","through":2},{"string":"B#3","through":2}]):
            with self.subTest(value=value), self.assertRaises(harp.InputError):
                plan(dict(event(["C4"]), let_ring=value), event([]))
        with self.assertRaises(harp.InputError):
            plan(dict(event(["Eb1"]), let_ring=[{"string":"D#1","through":2}]), event([]))

    def test_cli_status_and_invalid_data(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"score.json"
            for data in ('{"title":"a","title":"b"}', '{"events":null}', '{',
                         '{"title":"a","events":[{"cue":"x","notes":[],"slot":2}]}'):
                path.write_text(data)
                result = subprocess.run([sys.executable, "-B", "harp.py", str(path)], capture_output=True)
                self.assertEqual((result.returncode,result.stdout), (2,b""))
        out = subprocess.run([sys.executable,"-B","harp.py","examples/tight.json","--format","json"], capture_output=True)
        self.assertEqual(out.returncode,1)
        self.assertEqual(json.loads(out.stdout)["reason"], "window")
        for invalid in (True, -1, 9, 1.0):
            self.assertRaises(harp.InputError, plan, event([], invalid))


if __name__ == "__main__":
    unittest.main()
