import copy
import itertools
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
