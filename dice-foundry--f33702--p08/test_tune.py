from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import tempfile
import unittest
import foundry
from test_packet import cli, HERE


def independent_score(spec, faces):
    margins = []
    for a,b in spec["edges"]:
        outcomes = [int(x>y)-int(x<y) for x in faces[a] for y in faces[b]]
        if spec["rule"]=="majority":
            p = Fraction(outcomes.count(1),len(outcomes))
        else:
            decisions = [x for x in outcomes if x]
            p = Fraction(decisions.count(1),len(decisions)) if decisions else Fraction(1,2)
        margins.append(p-Fraction(1,2))
    return sum(m>0 for m in margins), sorted(margins)


class Tune(unittest.TestCase):
    def test_best_single_swap_against_position_oracle(self):
        original = json.loads((HERE/"proof/table-kit/design.json").read_text())
        faces = original["faces"]
        faces["Ember"][0], faces["Tide"][-1] = faces["Tide"][-1],faces["Ember"][0]
        for rule in ("majority","reroll"):
            spec = {**original["spec"],"rule":rule}
            best = independent_score(spec, faces)
            for a,b in combinations(faces,2):
                for i in range(len(faces[a])):
                    for j in range(len(faces[b])):
                        ds = {n:d.copy() for n,d in faces.items()}
                        ds[a][i],ds[b][j]=ds[b][j],ds[a][i]
                        best = max(best,independent_score(spec,ds))
            new,record = foundry.tune(spec,faces)
            self.assertEqual(best,independent_score(spec,new))
            self.assertEqual(Counter(sum(faces.values(),[])),Counter(sum(new.values(),[])))
            self.assertEqual(record["after"]["met"],best[0])

    def test_no_change_when_all_faces_identical(self):
        spec={"sizes":{"X":2,"Y":2},"edges":[["X","Y"]],"rule":"reroll","inventory":[3]*4}
        new,record=foundry.tune(spec,{"X":[3,3],"Y":[3,3]})
        self.assertIsNone(record["swap"])
        self.assertEqual(record["considered"],0)

    def test_tune_writes_reopenable_artifact(self):
        with tempfile.TemporaryDirectory() as t:
            p,q=Path(t)/"tuned",Path(t)/"reopened"
            r=cli("tune",HERE/"proof/table-kit/design.json",p)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(cli("open",p/"design.json",q).returncode,0)
            self.assertEqual((q/"matrix.csv").read_bytes(),(p/"matrix.csv").read_bytes())
            self.assertIn("before",json.loads((p/"swap.json").read_text()))
