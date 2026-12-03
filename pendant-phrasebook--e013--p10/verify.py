"""Independent fixture and end-to-end checks. Run at the project root."""
import array
import json
from math import sqrt
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave

from model import validate

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "examples/reed-walk.json"


def run(*args, status=0):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "phrasebook.py"), *map(str,args)],
                            capture_output=True, text=True)
    if result.returncode != status:
        raise AssertionError((result.returncode, result.stdout, result.stderr))
    return result.stdout or result.stderr


class Book(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base = json.loads(FIXTURE.read_text())

    def edited(self, **patch):
        edit = self.root / "lesson.json"
        edit.write_text(json.dumps({**self.base, **patch}))
        return edit

    def test_reopen_edit_and_restore(self):
        first, replay, edit = [self.root / x for x in ("first","replay","edit")]
        run("build", FIXTURE, first)
        run("build", first/"source.json", replay)
        for path in first.iterdir():
            self.assertEqual(path.read_bytes(), (replay/path.name).read_bytes())
        run("build", self.edited(tempo=72), edit)
        with wave.open(str(edit/"rehearsal.wav")) as f:
            self.assertAlmostEqual(f.getnframes()/f.getframerate(), 20*60/72, places=4)
        msg = run("build", self.edited(tempo=72), first, status=1)
        self.assertIn("已存在", msg)
        self.assertEqual(json.loads((first/"source.json").read_text())["tempo"],96)

    def test_complete_proofs_and_malformed_input(self):
        folk = ROOT/"examples/frere-jacques.json"
        proof = json.loads(run("check", folk, status=2))
        self.assertEqual((proof["lower_shift"],proof["upper_shift"]),(-2,-4))
        p = self.edited(chart={"C4":"xxxx","D4":"xoxx"},bars=["C4/2 Db4/2 D4/4"])
        proof = json.loads(run("check",p,status=2))
        self.assertEqual(proof["rejected_at_source_notes"],{"0":["C#4"]})
        p = self.edited(bars=["E4/8"])
        proof = json.loads(run("check",p))
        self.assertEqual(proof["legal_shifts"],list(range(-4,9)))
        run("build",p,self.root/"wrong", "--shift","9",status=1)
        self.assertFalse((self.root/"wrong").exists())
        for bar in ["~E4/8","D4/4 ~E4/4","R/8","E4/3","E4/2 !/6"]:
            run("build", self.edited(bars=[bar]), self.root/"invalid", status=1)
        p.write_text('{"format":"pendant/1","format":"pendant/1"}')
        self.assertIn("重复",run("check",p,status=1))
        self.assertFalse((self.root/"invalid").exists())

    def test_saved_shift_consistency(self):
        for bad, expected_source in [(5,"$.shift"),("5","$.shift"),(None,"$.shift"),(True,"$.shift")]:
            source = self.edited(shift=bad)
            target = self.root/"bad"
            for args in [("check",source),("build",source,target)]:
                result = json.loads(run(*args,status=1))
                self.assertEqual(result["legal_shifts"],[-2])
                self.assertEqual(result["selection"],{"value":bad,"field":expected_source,"valid":False})
            self.assertFalse(target.exists())
        for args in [("check",source,"--shift","4"),("build",source,target,"--shift","4")]:
            self.assertEqual(json.loads(run(*args,status=1))["selection"]["field"],"--shift")
        good = json.loads(run("check",source,"--shift","-2"))
        self.assertEqual(good["selection"],{"value":-2,"field":"--shift","valid":True})
        run("build",source,target,"--shift","-2")
        recovered = json.loads(run("check",target/"source.json"))
        self.assertEqual(recovered["selection"],{"value":-2,"field":"$.shift","valid":True})
        self.assertEqual(json.loads(run("check",FIXTURE))["selection"]["field"],"automatic")

    def test_pages_mask_and_print(self):
        folder = self.root/"proof"
        run("build",self.edited(bars=self.base["bars"]+["D4/8"]),folder)
        for file, names in [("recall.pdf",False),("teacher.pdf",True)]:
            pdf = folder/file
            info = subprocess.check_output(["pdfinfo",pdf],text=True)
            self.assertRegex(info,r"Pages:\s+2\b")
            self.assertRegex(info,r"Page size:.*\(A4\)")
            text = subprocess.check_output(["pdftotext","-layout",pdf,"-"],text=True)
            self.assertEqual(len(re.findall(r"\bTIE IN\b",text)), 4) # Includes page legends.
            self.assertEqual(bool(re.search(r"\bC#?4\b",text)), names)
            self.assertIn("REST",text)
            self.assertRegex(text,r"05\s+1\s+\+\s+2")
        for beats in [2,3,4]:
            p = self.edited(beats_per_bar=beats,bars=[f"E4/{beats*2}"])
            run("build",p,self.root/f"meter{beats}")

    def test_actual_pcm(self):
        with wave.open(str(ROOT/"demo/rehearsal.wav")) as f:
            self.assertEqual((f.getframerate(), f.getnchannels(), f.getnframes()),(16000,2,200000))
            raw = array.array("h",f.readframes(f.getnframes()))
            if sys.byteorder=="big":
                raw.byteswap()
        left, right = raw[::2], raw[1::2]
        def segment(ch,a,b):
            return ch[round(a*16000):round(b*16000)]
        self.assertFalse(any(segment(left,0,2.5)))
        self.assertFalse(any(segment(left,4.375,5.0)))
        self.assertFalse(any(segment(left,7.8125,8.125)))
        for beat in range(20):
            t = beat*0.625
            self.assertGreater(max(segment(right,t,t+.035)),3000)
            self.assertFalse(any(segment(right,t+.036,t+.624)))
        def pitch(a,b):
            samples = segment(left,a,b)
            rising = sum(x<=0<y for x,y in zip(samples,samples[1:]))
            return rising/(b-a)
        self.assertAlmostEqual(pitch(2.56,3.06),261.63,delta=2)
        self.assertAlmostEqual(pitch(3.15,3.4),277.18,delta=4)
        for boundary in [7.5,10]:
            data=segment(left,boundary-.005,boundary+.005)
            self.assertGreater(sqrt(sum(v*v for v in data)/len(data)),6000)
        print("\nPCM inspection: 20 click onsets; silent count-in and both rests; "
              f"pitch {pitch(2.56,3.06):.1f} and {pitch(3.15,3.4):.1f} Hz; "
              "two tie boundaries retain signal.",flush=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
