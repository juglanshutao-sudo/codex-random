import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from burr import SCORES, check_score, font, label_face, pull_states
from plate import burnish, impression, path_mask, rock

BASE = Path(__file__).resolve().parent

def cli(*args):
    return subprocess.run([sys.executable,str(BASE/"burr.py"),*map(str,args)],capture_output=True,text=True)

class PressTests(unittest.TestCase):
    def test_rocker_direction_and_replay(self):
        a,_=rock(320,7,[0])
        b,_=rock(320,7,[90])
        self.assertTrue(np.array_equal(a,rock(320,7,[0])[0]))
        self.assertFalse(np.array_equal(a,rock(320,8,[0])[0]))
        def rough(field,axis):
            return np.abs(np.diff(field,axis=axis)).mean()
        self.assertGreater(rough(a,0),2.5*rough(a,1))
        self.assertGreater(rough(b,1),2.5*rough(b,0))
        self.assertGreater(rock(320,7,[0,90])[0].mean(),a.mean())

    def test_local_burnish_retains_registration(self):
        burr,fibre=rock(320,47,[0,47,91,133])
        mask=path_mask((320,burr.shape[0]),[(.2,.45),(.7,.55)],.042,0)
        old=np.asarray(impression(burr,fibre))
        new=np.asarray(impression(burnish(burr,mask,.8),fibre))
        np.testing.assert_array_equal(old[mask==0],new[mask==0])
        self.assertTrue(np.all(new>=old))
        self.assertGreater(new[mask==1].astype(float).mean()-old[mask==1].mean(),20)
        np.testing.assert_array_equal(burnish(burr,mask,0),burr)

    def test_authored_state_sequences(self):
        for path in SCORES.glob("*.json"):
            with self.subTest(path=path):
                score=check_score(json.loads(path.read_text()))
                states=list(pull_states(score,path.parent,260,17))
                self.assertEqual(len(states),4)
                for (_,old),(_,new) in zip(states,states[1:]):
                    old,new=np.asarray(old),np.asarray(new)
                    self.assertTrue(np.all(new>=old))
                    self.assertGreater(float(new.mean()-old.mean()),.1)

    def test_archived_external_mask_replays_after_move(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            src=tmp/"source"
            src.mkdir()
            for name in ("transit.json","transit-mask.png"):
                (src/name).write_bytes((BASE/"examples"/name).read_bytes())
            dest=tmp/"archive"
            cmd=cli("edition",src/"transit.json","--seed",128,"--width",260,"-o",dest)
            self.assertEqual(cmd.returncode,0,cmd.stderr)
            for path in src.iterdir():
                path.unlink()
            moved=tmp/"relocated"
            dest.rename(moved)
            dest2=tmp/"replay"
            cmd=cli("edition",moved/"score.json","--seed",128,"--width",260,"-o",dest2)
            self.assertEqual(cmd.returncode,0,cmd.stderr)
            self.assertEqual((moved/"edition.json").read_bytes(),(dest2/"edition.json").read_bytes())
            one=tmp/"state.png"
            cmd=cli("pull",moved/"score.json","--width",260,"--seed",128,"--state",1,"-o",one)
            self.assertEqual(cmd.returncode,0,cmd.stderr)
            self.assertEqual(one.read_bytes(),(moved/"proof-01.png").read_bytes())
            again=cli("pull","moth","--width",260,"-o",one)
            self.assertEqual(again.returncode,2)
            self.assertEqual(one.read_bytes(),(moved/"proof-01.png").read_bytes())

    def test_custom_caption_font_survives_archiving(self):
        example=BASE/"examples"
        score=json.loads((example/"transit-zh.json").read_text())
        with self.assertRaisesRegex(ValueError,"font lacks"):
            label_face({**score,"font":None},example)
        face=font(40,label_face(score,example))
        glyphs={bytes(face.getmask(ch)) for ch in "印刷覆版"}
        self.assertEqual(len(glyphs),4)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"edition"
            result=cli("edition",example/"transit-zh.json","--width",413,"--seed",809,"--dpi",180,"-o",out)
            self.assertEqual(result.returncode,0,result.stderr)
            moved=Path(tmp)/"moved"
            out.rename(moved)
            archived=json.loads((moved/"score.json").read_text())
            self.assertTrue((moved/archived["font_license"]).is_file())
            replay=Path(tmp)/"reopened.png"
            result=cli("pull",moved/"score.json","--width",413,"--seed",809,"--dpi",180,"-o",replay)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(replay.read_bytes(),(moved/"proof-02.png").read_bytes())

    def test_difference_measures_actual_archived_pixels(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ed=root/"edition"
            result=cli("edition","beacon","--width",300,"--dpi",150,"--seed",11,"-o",ed)
            self.assertEqual(result.returncode,0,result.stderr)
            result=cli("compare",ed,"--from-state",2,"--to-state",3,"--threshold",12,"--at",1,1,"-o",root/"maps")
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads((root/"maps/change.json").read_text())
            planes=[]
            for state in (2,3):
                with Image.open(ed/f"proof-{state:02d}.png") as im:
                    planes.append(np.asarray(im.crop((22,22,322,238)).convert("L"),dtype="int16"))
            actual=planes[1]-planes[0]
            with Image.open(root/"maps/lift.png") as im:
                np.testing.assert_array_equal(actual,np.asarray(im))
            selected=actual>=12
            with Image.open(root/"maps/threshold.png") as im:
                np.testing.assert_array_equal(selected,np.asarray(im)>0)
            self.assertEqual(report["qualified_pixels"],int(selected.sum()))
            self.assertAlmostEqual(report["nominal_area_mm2"],int(selected.sum())*(25.4/150)**2)
            self.assertEqual(report["detail_bbox_xyxy_exclusive"],[236,152,300,216])
            result=cli("compare",ed,"--from-state",2,"--to-state",3,"--threshold",255,"-o",root/"quiet")
            self.assertEqual(result.returncode,0,result.stderr)
            empty=json.loads((root/"quiet/change.json").read_text())
            self.assertEqual(empty["qualified_pixels"],0)
            self.assertIsNone(empty["bbox_xyxy_exclusive"])
            with Image.open(ed/"proof-02.png") as im:
                damaged=im.copy()
            damaged.putpixel((30,30),(255,0,0))
            damaged.save(ed/"proof-02.png")
            result=cli("compare",ed,"--from-state",2,"--to-state",3,"-o",root/"invalid")
            self.assertEqual(result.returncode,2)
            self.assertIn("hash mismatch",result.stderr)
            self.assertFalse((root/"invalid").exists())

    def test_edition_rejects_bad_masks_without_partial_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            spec=json.loads((BASE/"examples/transit.json").read_text())
            spec["states"][0]["tools"][0]["image"]="test.png"
            (tmp/"test.json").write_text(json.dumps(spec))
            dest=tmp/"edition"
            for mode in ("missing","RGB"):
                if mode=="RGB":
                    Image.new("RGB",(16,16)).save(tmp/"test.png")
                cmd=cli("edition",tmp/"test.json","--width",240,"-o",dest)
                self.assertEqual(cmd.returncode,2)
                self.assertFalse(dest.exists())
                self.assertEqual(list(tmp.glob(".burr-field-*")),[])
            cmd=cli("pull","beacon","--width",260,"--state",20,"-o",tmp/"bad.png")
            self.assertEqual(cmd.returncode,2)
            self.assertFalse((tmp/"bad.png").exists())

if __name__=="__main__":
    unittest.main()
