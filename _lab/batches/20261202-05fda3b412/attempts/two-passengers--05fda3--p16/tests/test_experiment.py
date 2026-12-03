import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from experiment import blind_pack, matrix, variant

class Experiment(unittest.TestCase):
    def test事件不动四格效果可复核(self):
        score=json.loads((ROOT/"score.json").read_text())
        original=json.dumps(score)
        for moving in (False,True):
            for closed in (False,True):
                s=variant(score,moving,closed)
                self.assertEqual(s["events"],score["events"])
                self.assertEqual(s["listeners"],score["listeners"])
                self.assertEqual(s["door"]["occlusion_enabled"],closed)
                if not moving:
                    self.assertEqual(s["frames"]["train"][0][1:],s["frames"]["train"][-1][1:])
        self.assertEqual(json.dumps(score),original)
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            dest=Path(d)
            rows,effects=matrix(dest,audio=True)
            self.assertEqual(len(rows),8)
            for label in "AB":
                self.assertEqual((dest/f"depart-seal/side-{label}.wav").read_bytes(),
                                 (ROOT/f"demo/side-{label}.wav").read_bytes())
            for cue,expected,signed_move in [("steps",15.80,-1.44),("wheels",28.05,7.06)]:
                row=next(r for r in effects if r["cue"]==cue)
                self.assertAlmostEqual(row["normal_db"],expected,delta=.015)
                self.assertAlmostEqual(row["move_given_seal_db"],signed_move,delta=.015)
                self.assertAlmostEqual(row["baseline_db"] + row["move_given_open_db"] +
                                       row["door_given_park_db"] + row["interaction_db"],
                                       row["normal_db"],places=10)
                self.assertEqual(len({r["dry_sha256"] for r in rows if r["cue"]==cue}),1)

    def test匿名包材料匹配单独答案且不会覆盖(self):
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/"session"
            blind_pack(output)
            handout=output/"handout"
            self.assertEqual({p.name for p in handout.iterdir()},{"X.wav","Y.wav","听前读我.txt"})
            key=json.loads((output/"host/key.json").read_text())
            self.assertEqual({record["side"] for record in key.values()},{"A","B"})
            for name, info in key.items():
                contents=(handout/f"{name}.wav").read_bytes()
                self.assertEqual(hashlib.sha256(contents).hexdigest(),info["sha256"])
                self.assertEqual(contents,(ROOT/"demo"/f"side-{info['side']}.wav").read_bytes())
            with self.assertRaisesRegex(ValueError,"已存在"):
                blind_pack(output)
            self.assertEqual(key,json.loads((output/"host/key.json").read_text()))
