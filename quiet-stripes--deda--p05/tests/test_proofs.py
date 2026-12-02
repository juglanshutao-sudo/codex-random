from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from PIL import Image

from stripecheck import inspect

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
ROWS = [42,87,99]


class Proofs(unittest.TestCase):
    def test_external_quiet_gap(self):
        report = inspect(SAMPLES/"commons.png", ROWS)
        self.assertEqual(report["status"],"review")
        row = report["rows"][0]
        self.assertEqual(row["decoded"], "6005809655035")
        self.assertEqual(row["quiet"]["left"]["deficit_px"],2)
        self.assertEqual(row["quiet"]["right"]["deficit_px"],0)
        self.assertEqual(row["span"],[20,210])
        self.assertEqual(len(row["bits"]),95)
        self.assertEqual(sum(len(g["bits"]) for g in row["groups"]),95)

    def test_nonintegral_pitch(self):
        report = inspect(SAMPLES/"proof.png")
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["decoded_counts"], {"4006381333931":5})

    def test_damaged(self):
        r = inspect(SAMPLES/"scuff.png", ROWS)
        self.assertEqual(r["status"],"review")
        self.assertEqual(r["rows"][1]["different_modules"],[12])
        self.assertEqual(r["rows"][1]["issues"],["left_parity"])

    def test_checksum(self):
        r = inspect(SAMPLES/"checksum.png", ROWS)
        self.assertEqual(r["decoded_counts"],{})
        self.assertEqual(r["rows"][0]["expected_check"],"1")
        self.assertEqual(r["rows"][0]["issues"],["checksum"])

    def test_conflicts(self):
        r = inspect(SAMPLES/"disagree.png", ROWS)
        self.assertEqual(r["status"],"conflict")
        self.assertEqual(len(r["decoded_counts"]),2)

    def test_boundaries_and_transparency(self):
        with Image.open(SAMPLES/"commons.png") as im, tempfile.TemporaryDirectory() as t:
            padded = Image.new("RGBA",(226,130),(83,55,222,0))
            # External 190px code with exactly 22px left and 14px right.
            padded.paste(im.crop((20,0,210,130)),(22,0))
            target = Path(t)/"proof.png"
            padded.save(target)
            self.assertEqual(inspect(target,[42])["status"], "pass")
            cut = padded.crop((0,0,225,130))
            cut.save(target)
            self.assertEqual(inspect(target,[42])["rows"][0]["quiet"]["right"]["deficit_px"],1)

    def test_blank_and_multiple(self):
        with Image.open(SAMPLES/"proof.png") as im, tempfile.TemporaryDirectory() as t:
            target = Path(t)/"double.png"
            double = Image.new("L",(im.width*2,im.height),255)
            double.save(target)
            self.assertEqual(inspect(target,[42])["status"],"unreadable")
            double.paste(im); double.paste(im,(im.width,0)); double.save(target)
            self.assertEqual(inspect(target,[42])["rows"][0]["issues"],["multiple_symbols"])

    def test_cli_export_and_errors(self):
        import json
        def run(*args):
            return subprocess.run([sys.executable,str(ROOT/"stripecheck.py"),*map(str,args)], capture_output=True)
        with tempfile.TemporaryDirectory() as t:
            target=Path(t)/"read.json"
            self.assertEqual(run(SAMPLES/"commons.png","--json",target).returncode,1)
            self.assertEqual(json.loads(target.read_text())["status"],"review")
            self.assertEqual(run(SAMPLES/"proof.png","--json",target).returncode,0)
            before=target.read_bytes()
            for bad in ("-1","2,2","176","bogus"):
                self.assertEqual(run(SAMPLES/"proof.png","--rows",bad,"--json",target).returncode,2)
            self.assertEqual(target.read_bytes(),before)
            self.assertEqual(run(target).returncode,2)
            self.assertEqual(run(SAMPLES/"proof.png","--json",SAMPLES/"proof.png").returncode,2)
