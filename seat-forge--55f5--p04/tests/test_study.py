import json
from pathlib import Path
import unittest

from seatforge import blocks, boston, deferred, parse_market
from study import panel, stable_oracle

ROOT = Path(__file__).resolve().parents[1]


class StudyControls(unittest.TestCase):
    def test_pairing_and_capacity_treatment(self):
        for seed in range(1, 31):
            d = panel(seed, "diffuse", 4)
            c = panel(seed, "concentrated", 4)
            self.assertEqual(d["priorities"], c["priorities"])
            self.assertEqual(c["students"], panel(seed, "concentrated", 3)["students"])
            for i, prefs in d["students"].items():
                self.assertEqual(len(prefs), len(c["students"][i]))
                if prefs != c["students"][i]:
                    self.assertEqual(c["students"][i][0], "S0")
                    self.assertEqual(c["students"][i][1:], [s for s in prefs if s != "S0"][:len(prefs)-1])

    def test_enumerated_oracle_matches_hand_calculation(self):
        m = parse_market(json.loads((ROOT / "examples" / "crossing.json").read_text()))
        self.assertEqual(stable_oracle(m), [(0, 1, None)])
        self.assertEqual(blocks(m, (None, None, None)), [(0,0),(0,1),(1,0),(1,1),(2,1)])

    def test_label_changes_preserve_assignments(self):
        data = panel(123, "concentrated", 3)
        rename = {s: "z" + str(99-i) for i,s in enumerate(data["students"])}
        inverse = {v:k for k,v in rename.items()}
        changed = {"students": {rename[i]:p for i,p in data["students"].items()},
                   "capacities":data["capacities"],
                   "priorities":{s:[rename[i] for i in p] for s,p in data["priorities"].items()}}
        m, m2 = parse_market(data), parse_market(changed)
        for rule in (boston,deferred):
            original = dict(zip(m.students,rule(m,m.prefs)))
            renamed = {inverse[i]:s for i,s in zip(m2.students,rule(m2,m2.prefs))}
            self.assertEqual(original, renamed)

    def test_zero_student_market(self):
        m = parse_market({"students":{}, "priorities":{}, "capacities":{}})
        self.assertEqual(deferred(m,()), ())
        self.assertEqual(boston(m,()), ())
        self.assertEqual(stable_oracle(m), [()])
