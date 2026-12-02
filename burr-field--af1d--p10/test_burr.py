import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from burr import SCORES, check_score, pull_states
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
