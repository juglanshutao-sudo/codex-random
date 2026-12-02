"""Exercise the public preflight command on ground-truth and deliberately damaged PDFs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import fitz

from mirror import ROOT, make
from optics import Setup, screen_to_paper


class Preflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace=TemporaryDirectory()
        cls.good=Path(cls.workspace.name)/"good"
        cls.source=ROOT/"examples"/"kingfisher.png"
        make(cls.source,cls.good,Setup(),72)
        cls.report=json.loads((cls.good/"report.json").read_text())
        cls.pdf=(cls.good/"plate.pdf").read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.workspace.cleanup()

    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory=Path(tmp.name)
        self.path=self.directory/"plate.pdf"
        self.path.write_bytes(self.pdf)
        self.record=self.report.copy()

    def run_check(self,*flags):
        (self.directory/"report.json").write_text(json.dumps(self.record))
        return subprocess.run([sys.executable,"-B",str(ROOT/"verify.py"),str(self.directory),
                               str(self.source),*flags],capture_output=True,text=True)

    def resign(self):
        self.record["pdf_sha256"]=hashlib.sha256(self.path.read_bytes()).hexdigest()

    def overpaint(self,polygon):
        with fitz.open(stream=self.pdf,filetype="pdf") as document:
            page=document[0]
            page.draw_polyline(polygon,color=None,fill=(1,1,1),closePath=True)
            self.path.write_bytes(document.tobytes())
        self.resign()

    def test_replaced_white_pdf(self):
        with fitz.open() as blank:
            blank.new_page(width=297*72/25.4,height=210*72/25.4)
            self.path.write_bytes(blank.tobytes())
        answer=self.run_check("--proof",str(self.directory/"wrong.png"))
        self.assertEqual(answer.returncode,2)
        self.assertIn("SHA-256",answer.stderr)
        self.assertFalse((self.directory/"wrong.png").exists())
        self.resign()
        answer=self.run_check()
        self.assertEqual(answer.returncode,2)
        self.assertIn("定位圈",answer.stderr)

    def test_matching_file_hash_but_blank_ink(self):
        k=72/25.4
        self.overpaint([fitz.Point(x*k,y*k) for x,y in [(8,17),(289,17),(289,194),(8,194)]])
        answer=self.run_check()
        self.assertEqual(answer.returncode,2)
        self.assertIn("全图平均色差",answer.stderr)

    def test_small_patch_fails_local_limit(self):
        points=[]
        for u,v in [(-12,11),(-7,11),(-7,15),(-12,15)]:
            x,y,st=screen_to_paper(Setup(),u,v)
            self.assertEqual(st,0)
            points.append(fitz.Point(float(x)*72/25.4,float(y)*72/25.4))
        self.overpaint(points)
        answer=self.run_check()
        self.assertEqual(answer.returncode,2)
        self.assertIn("局部平均色差",answer.stderr)
        measured=self.run_check("--max-tile-mae","255")
        self.assertEqual(measured.returncode,0)
        stats=json.loads(measured.stdout)
        self.assertLess(stats["visible_rgb_mean_absolute_error_0_255"],12)
        self.assertGreater(stats["worst_visible_tile_mae_0_255"],45)

    def test_hidden_ruler(self):
        k=72/25.4
        self.overpaint([fitz.Point(x*k,y*k) for x,y in [(260,198),(293,198),(293,208),(260,208)]])
        answer=self.run_check()
        self.assertEqual(answer.returncode,2)
        self.assertIn("栅格校准标记",answer.stderr)

    def test_registration_mismatch(self):
        self.record["setup_mm"]={**self.record["setup_mm"],"center_x":147.5}
        answer=self.run_check()
        self.assertEqual(answer.returncode,2)
        self.assertIn("定位圈",answer.stderr)

    def test_good_legacy_and_strict_coverage(self):
        self.record["schema"]=1
        self.record.pop("pdf_sha256")
        answer=self.run_check("--min-visible","1")
        self.assertEqual(answer.returncode,0)
        stats=json.loads(answer.stdout)
        self.assertEqual(stats["pdf_identity"],"legacy_unrecorded")
        self.assertAlmostEqual(stats["calibration_marks"]["ruler_length_mm"],20.,places=3)
        self.record["setup_mm"]={**self.record["setup_mm"],"frame_width":42.,"aim":34.}
        answer=self.run_check("--min-visible","1")
        self.assertEqual(answer.returncode,2)
        self.assertIn("可见比例",answer.stderr)

    def test_empty_or_unknown_threshold(self):
        for limit in ["nan","-1","300"]:
            answer=self.run_check("--max-mae",limit)
            self.assertEqual(answer.returncode,2)
            self.assertIn("阈值",answer.stderr)


if __name__=="__main__":
    unittest.main()
