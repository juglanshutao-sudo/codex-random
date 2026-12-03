"""Verify that the cut-and-repeat cards and actual PCM agree."""
from array import array
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave

from verify import ROOT, FIXTURE, run


class Practice(unittest.TestCase):
    def setUp(self):
        self.env = TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.env.cleanup)
        self.work = Path(self.env.name)
        self.score = json.loads(FIXTURE.read_text())

    def save(self,bars):
        path=self.work/"custom.json"
        path.write_text(json.dumps({**self.score,"bars":bars}))
        return path

    def test_ranking_and_boundary(self):
        folder=self.work/"auto"
        run("practice",FIXTURE,folder)
        report=json.loads((folder/"changes.json").read_text())
        self.assertEqual(report["ranked_count"],12)
        self.assertEqual(report["selected"]["moves"],[
            {"finger":"Right middle","before":"closed","after":"half"}])
        self.assertEqual(report["ranked"][1]["to"],{"bar":1,"beat":2,"offbeat":True})
        self.assertEqual(report["ranked"][2]["moves"],[
            {"finger":"Left middle","before":"open","after":"closed"},
            {"finger":"Right index","before":"closed","after":"open"}])
        source=self.save(["C4/8","C5/2 ~C5/6"])
        pair=self.work/"crossbar"
        run("practice",source,pair,"--repeat","2")
        report=json.loads((pair/"changes.json").read_text())
        self.assertEqual((report["ranked_count"],report["source_bars"]),(1,[1,2]))
        self.assertEqual((report["selected"]["weight"],report["selected"]["notes"]),(4,["C4","C5"]))
        self.assertEqual(json.loads((pair/"source.json").read_text())["bars"],
                         ["C4/8","C5/2 ~C5/6"]*2)
        for bars in [["C4/2 R/4 C5/2"],["C4/2 ~C4/6"],["C4/4 C4/4"]]:
            msg=run("practice",self.save(bars),self.work/"absent",status=1)
            self.assertIn("没有相邻换指",msg)
            self.assertFalse((self.work/"absent").exists())

    def test_saved_demo_and_pcm(self):
        demo=ROOT/"practice-demo"
        result=self.work/"rebuilt"
        run("practice",ROOT/"demo/source.json",result,"--bar","3","--tempo","72","--repeat","3")
        reopened=self.work/"reopened"
        run("build",demo/"source.json",reopened)
        for path in demo.iterdir():
            self.assertEqual(path.read_bytes(),(result/path.name).read_bytes())
        for path in reopened.iterdir():
            self.assertEqual(path.read_bytes(),(demo/path.name).read_bytes())
        saved=json.loads((demo/"source.json").read_text())
        self.assertEqual(saved["bars"],["E4/1 R/1 D4/2 A4/2 D5/2"]*3)
        report=json.loads((demo/"changes.json").read_text())
        self.assertTrue(report["entry_tie_reattacked"])
        self.assertEqual(report["selected"]["notes"],["C4","G4"])
        pdf_text=lambda file:subprocess.check_output(["pdftotext","-layout",demo/file,"-"],text=True)
        teacher=pdf_text("teacher.pdf")
        self.assertEqual(len(re.findall(r"\bC4\b",teacher)),3)
        self.assertEqual(len(re.findall(r"\bREST\b",teacher)),4) # one legend
        self.assertEqual(len(re.findall(r"\bTIE IN\b",teacher)),1) # legend only
        self.assertNotRegex(pdf_text("recall.pdf"),r"\bC4\b")
        self.assertIn("BAR 3 / BEAT 3",pdf_text("focus.pdf"))
        with wave.open(str(demo/"rehearsal.wav")) as wav:
            rate=wav.getframerate()
            pcm=array("h",wav.readframes(wav.getnframes()))
            if sys.byteorder=="big":
                pcm.byteswap()
            self.assertEqual((wav.getnframes(),wav.getnchannels()),(213333,2))
        left,right=pcm[0::2],pcm[1::2]
        frame=lambda beat:round(beat*60/72*rate)
        self.assertFalse(any(left[:frame(4)]))
        for beat in range(16):
            self.assertGreater(max(right[frame(beat):frame(beat)+500]),3000)
        for start in (4,8,12):
            self.assertFalse(any(left[frame(start+.5):frame(start+1)]))
            for offset,expect in [(0,293.66),(1,261.63),(2,392),(3,523.25)]:
                a=frame(start+offset)+500
                seg=left[a:a+4000]
                crossings=sum(v<=0<w for v,w in zip(seg,seg[1:]))
                self.assertAlmostEqual(crossings*4,expect,delta=4)
        print("\nReed Walk: 12 changes, original bar 3. Three passes, each D4 / rest / C4 / G4 / C5. "
              "16 click onsets; 213333 stereo frames; 5 reopened files identical.",flush=True)

    def test_invalid_options_leave_no_bundle(self):
        dest=self.work/"reject"
        for extra in [["--bar","0"],["--bar","7"],["--repeat","1"],["--tempo","250"]]:
            run("practice",FIXTURE,dest,*extra,status=1)
            self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
