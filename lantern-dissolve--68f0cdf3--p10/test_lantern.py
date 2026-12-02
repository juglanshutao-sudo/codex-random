import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr

import numpy as np
from PIL import Image, ImageDraw

from lantern import main
from render import Screen, storyboard
from score import ScoreError, compile_show, defaults, read_show


class BoothTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.show=defaults("Rehearsal")
        self.show["opening_ms"]=0
        for i,color in enumerate(("black","white","red","blue","green")):
            path=self.root/f"s{i}.png"
            Image.new("RGB",(32,20),color).save(path)
            self.show["slides"].append({"title":f"Scene {i+1}","image":path.name,"hold_ms":1000,
                                        "fade_ms":1000,"curve":"linear"})

    def run_cli(self,*args):
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            return main(list(map(str,args)))

    def test_exact_fit_and_one_ms_short(self):
        self.show["projectors"]["B"]["advance_ms"]=999
        perf=compile_show(self.show,self.root)
        self.assertEqual([r["margin_ms"] for r in perf.windows],[0,1,0])
        self.show["slides"][1]["hold_ms"]=999
        with self.assertRaisesRegex(ScoreError,"增加 1 ms"):
            compile_show(self.show,self.root)

    def test_lights_out_across_every_machine_move(self):
        self.show["projectors"]["A"]["advance_ms"]=700
        perf=compile_show(self.show,self.root)
        for window in perf.windows:
            for segment in perf.segments:
                overlap=max(window["start_ms"],segment.start)<min(window["ready_ms"],segment.end)
                if overlap:
                    active={("A","B")[k%2] for k in (segment.left,segment.right) if k is not None}
                    self.assertNotIn(window["bank"],active)

    def test_capacity_and_repeated_art_have_physical_slots(self):
        self.show["slides"][2]["image"]="s0.png"
        perf=compile_show(self.show,self.root)
        self.assertEqual([r["image"] for r in perf.trays["A"]],["s0.png","s0.png","s4.png"])
        self.show["projectors"]["A"]["capacity"]=2
        with self.assertRaisesRegex(ScoreError,"第 3 孔"):
            compile_show(self.show,self.root)

    def test_short_end_holds_use_preloaded_gates(self):
        self.show["slides"]=self.show["slides"][:2]
        for s in self.show["slides"]: s["hold_ms"]=0
        perf=compile_show(self.show,self.root)
        self.assertEqual(perf.windows,[])
        self.assertEqual(perf.total_ms,2000)

    def test_linear_light_and_timestamp_boundaries(self):
        self.show["slides"]=self.show["slides"][:2]
        perf=compile_show(self.show,self.root)
        screen=Screen(self.show,self.root,perf,(32,20))
        values=[screen.frame(t).getpixel((12,10))[0] for t in [0,1000,1500,2000,3000,3500,4000]]
        self.assertEqual(values,[0,0,188,255,255,188,0])

    def test_cut_and_opening_from_black(self):
        self.show["slides"]=self.show["slides"][:2]
        self.show["slides"][0]["image"]="s2.png"
        self.show["slides"][0]["fade_ms"]=0
        self.show["opening_ms"]=100
        perf=compile_show(self.show,self.root)
        screen=Screen(self.show,self.root,perf,(32,20))
        self.assertEqual(screen.frame(50).getpixel((16,10)),(188,0,0))
        self.assertEqual(screen.frame(1100).getpixel((16,10)),(255,255,255))

    def test_invalid_manifest_and_missing_asset(self):
        self.show["slides"][0]["hold_ms"]=True
        with self.assertRaises(ScoreError):
            compile_show(self.show,self.root)
        self.show["slides"][0].update(hold_ms=20,image="missing.jpg")
        with self.assertRaisesRegex(ScoreError,"片 1"):
            compile_show(self.show,self.root)

    def test_import_edit_move_reopen_export(self):
        book=self.root/"book"
        self.assertEqual(self.run_cli("new",book,self.root/"s0.png",self.root/"s1.png"),0)
        moved=self.root/"moved"
        book.rename(moved)
        path=moved/"show.json"
        self.assertEqual(self.run_cli("order",path,2,1),0)
        self.assertEqual(self.run_cli("set",path,1,"--hold",1700,"--title","调序后"),0)
        stored=read_show(path)
        self.assertEqual(stored["slides"][0]["image"],"assets/002.png")
        self.assertEqual(stored["slides"][0]["hold_ms"],1700)
        out=self.root/"exports"
        self.assertEqual(self.run_cli("build",path,out,"--sheets-only"),0)
        with (out/"tray-A.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(list(csv.DictReader(f))[0]["title"],"调序后")
        before=path.read_bytes()
        self.assertEqual(self.run_cli("order",path,1,1),2)
        self.assertEqual(before,path.read_bytes())
        self.assertEqual(self.run_cli("build",path,out,"--sheets-only"),2)

    def test_contact_print_names_hold_transition_opening_and_final_black(self):
        slides = self.show["slides"]
        slides[0]["fade_ms"] = 0
        self.show["slides"] = (slides * 4)[:19]
        self.show["opening_ms"] = 900
        perf = compile_show(self.show, self.root)
        labels = []
        original_text = ImageDraw.ImageDraw.text

        def record(draw, xy, text, **options):
            labels.append(text)
            return original_text(draw, xy, text, **options)

        with patch.object(ImageDraw.ImageDraw, "text", record):
            storyboard(self.show, self.root, perf, self.root)
        self.assertEqual(labels.count("开场  由全黑起灯  900 ms"), 2)
        self.assertIn("A01   驻留  1000 ms", labels)
        self.assertIn("切至 B01   0 ms", labels)
        self.assertIn("叠化至 A02   1000 ms", labels)
        self.assertIn("收光至全黑   1000 ms", labels)
        self.assertIn("末幕收光 00:33.900   /   全黑 00:34.900", labels)
        self.assertTrue((self.root/"contact-2.jpg").exists())

    def test_failed_import_leaves_destination_absent(self):
        out=self.root/"book"
        self.assertEqual(self.run_cli("new",out,self.root/"s0.png",self.root/"missing"),2)
        self.assertFalse(out.exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg toolchain")
    def test_decode_real_movie_middle_pixel_and_length(self):
        show=self.show
        show["slides"]=show["slides"][:2]
        for s in show["slides"]: s.update(hold_ms=200,fade_ms=400)
        path=self.root/"show.json"
        path.write_text(json.dumps(show))
        out=self.root/"render"
        self.assertEqual(self.run_cli("build",path,out,"--fps",10,"--size","32x20"),0)
        video=out/"projection.mp4"
        raw=subprocess.check_output(["ffmpeg","-loglevel","error","-threads","1","-i",str(video),
                                     "-f","rawvideo","-pix_fmt","rgb24","-threads","1","-"])
        frames=np.frombuffer(raw,np.uint8).reshape(-1,20,32,3)
        self.assertEqual(len(frames),12)
        self.assertLessEqual(abs(int(frames[4,10,16,0])-188),3)
        self.assertGreater(int(frames[6,10,16,0]),250)


if __name__=="__main__":
    unittest.main()
