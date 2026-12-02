import json
import tempfile
import unittest
from itertools import product
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from mechanism import Rig, Score, reveal_amount
from artwork import CY, Poster
from render import export, selected, ticks

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT/"scores"/"pocket-weather.json"


def sample():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


class RigTests(unittest.TestCase):
    def test_closed_runner_on_mast_for_all_corners(self):
        for b, c, g in product((1.02, 1.5),(.6,1.5),(.45,.9)):
            doc = sample()
            doc["rig"] = dict(stretcher=b, outer=c, gear=g)
            art = Poster(Score.parse(doc),384)
            for i in range(101):
                p = art.rig.pose(i/100)
                self.assertLessEqual(CY+art.scale*p.runner,451.000001)
                self.assertLessEqual(CY+art.scale*p.tip[1],430)
                self.assertGreaterEqual(p.elbow[1],0)

    def test_visibility_depends_on_spread_and_order(self):
        for u in (.05,.2,.5,.7,.95):
            self.assertEqual(reveal_amount(u,0,.65,"left"),0)
            self.assertEqual(reveal_amount(u,.65,.65,"left"),1)
            self.assertAlmostEqual(reveal_amount(u,.31,.65,"left"),reveal_amount(1-u,.31,.65,"right"))
        self.assertGreater(reveal_amount(.5,.3,.65,"center"),reveal_amount(0,.3,.65,"center"))
        narrow, wide = Rig.parse({"outer":.6}), Rig.parse({"outer":1.5})
        self.assertNotEqual(narrow.pose(.5).tip,wide.pose(.5).tip)

    def test_score_rejects_invalid_values(self):
        for edit in ({"bpm":10**400},{"bpm":float("nan")},{"fps":True},{"rig":{"gear":.1}},
                     {"cues":[{"text":"ok","beats":[.1,.1,.1]}],"bpm":240},
                     {"cues":[{"text":"x","beats":[16,16,16]}],"fps":30,"bpm":30},
                     {"cues":[{"text":"   "}]},{"rig":{"stetcher":1.2}}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                Score.parse(sample() | edit)


class WorkflowTests(unittest.TestCase):
    def test_timeline_quantization_and_key_selection(self):
        s = Score.parse(sample())
        frames = s.timeline()
        self.assertEqual(len(frames),115)
        art = Poster(s,384)
        chosen = selected(art)
        for i,cue in enumerate(s.cues):
            five = [frames[j] for j in chosen[5*i:5*i+5]]
            self.assertEqual([f.phase for f in five],["opening","opening","hold","closing","closing"])
            self.assertEqual((five[0].aperture,five[2].aperture,five[4].aperture),(0,cue.peak,0))
            self.assertTrue(0 < five[1].aperture < five[2].aperture)
        self.assertEqual(ticks(115,s.fps)*10,7190)

    def test_full_export_and_transparent_proofs(self):
        s = Score.parse({"title":"Test", "fps":12, "bpm":120, "cues":[{"text":"g.","beats":[1,1,1]}]})
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"loop"
            data = export(s,dest,384,all_frames=True,layers=True)
            reopened = json.loads((dest/"frames.json").read_text())
            self.assertEqual(reopened,data)
            self.assertEqual(len(list((dest/"type").glob("*.png"))),18)
            with Image.open(dest/"loop.gif") as movie:
                self.assertEqual((movie.size,movie.n_frames,movie.info["loop"]),((384,256),18,0))
                for i,record in enumerate(data["frames"]):
                    movie.seek(i)
                    movie.load()
                    self.assertEqual(movie.info["duration"],record["duration_ms"])
            for i in (0,8,17):
                pro = Path(tmp)/f"proof{i}"
                export(s,pro,384,proof=i)
                with Image.open(pro/"type.png") as a, Image.open(dest/"type"/f"{i:04}.png") as b:
                    self.assertEqual(a.tobytes(),b.tobytes())
                    self.assertEqual(bool(a.getchannel("A").getbbox()),i==8)
            with self.assertRaises(ValueError):
                export(s,dest,384)
            with self.assertRaises(ValueError):
                export(s,Path(tmp)/"out-of-range",384,proof=18)
            self.assertFalse((Path(tmp)/"out-of-range").exists())
            sheets = list(dest.glob("frames-*.png"))
            self.assertEqual([p.name for p in sheets],["frames-000.png"])
            with Image.open(dest/"contact.png") as sheet, Image.open(dest/"loop.gif") as movie:
                for cell,i in enumerate(data["contact_frames"]):
                    movie.seek(i)
                    target = movie.convert("RGB").resize((282,188),Image.Resampling.LANCZOS)
                    x = 24+292*cell
                    tile = sheet.crop((x+1,77,x+281,263))
                    crop = target.crop((1,1,281,187))
                    mean_diff = max(ImageStat.Stat(ImageChops.difference(tile,crop)).mean)
                    self.assertLess(mean_diff,.15)


if __name__ == "__main__":
    unittest.main(verbosity=2)
