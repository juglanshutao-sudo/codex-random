"""Regression checks for acceptance findings against public CLI entry points."""
import contextlib
import copy
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from examples.make_demo import make, write
from index00 import main


class Deliveries(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.inputs = self.root / "inputs"
        make(self.inputs)
        self.package = self.root / "package"
        self.cue = self.inputs / "split.cue"
        self.assertEqual(self.cli("export", self.cue, self.package)[0], 0)
        self.manifest = self.package / "manifest.json"
        self.valid = json.loads(self.manifest.read_text())

    def cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main([str(arg) for arg in args])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_frozen_v1_receipt_and_sidecar(self):
        baseline = Path(__file__).parent / "evidence/v1-manifest.json"
        self.manifest.write_bytes(baseline.read_bytes())
        (self.package/"accession.txt").write_text("Received 2026-12-01.")
        self.assertEqual(self.cli("verify", self.cue, self.package)[0], 0)
        self.assertEqual(self.cli("rebuild", self.package, self.root/"restored.wav")[0], 0)

    def test_extra_playable_and_missing_output(self):
        bad = self.package / "track-03.WAV"
        shutil.copyfile(self.package/"track-02.wav", bad)
        for args in [("verify", self.cue, self.package), ("rebuild", self.package, self.root/"restored.wav")]:
            status, _, reason = self.cli(*args)
            self.assertEqual(status, 2)
            self.assertIn(bad.name, reason)
        bad.unlink()
        (self.package/"track-02.wav").unlink()
        status, _, reason = self.cli("verify", self.cue, self.package)
        self.assertEqual(status, 2)
        self.assertIn("track-02.wav", reason)

    def test_exactly_typed_canonical_ledger(self):
        mutations = [
            (("indices",0,"track"), True), (("indices",0,"index"), 1.0),
            (("indices",0,"disc_frame"), False), (("indices",0,"source_frame"), 0.0),
            (("spans",0,"source_start"), False), (("spans",0,"output_start"), 0.0),
            (("spans",0,"disc_start"), False), (("frames",), float(self.valid["frames"])),
            (("sample_rate",), 44100.0), (("sources","side A.wav"), 28812.0),
            (("output_frames","track-01.wav"), 28812.0),
            (("indices",1,"source_frame"), 0), (("spans",1,"source_start"), 0),
            (("format",), "index00/3"), (("extension",), "unknown")
        ]
        for keys, value in mutations:
            with self.subTest(keys=keys):
                forged = copy.deepcopy(self.valid)
                node = forged
                for key in keys[:-1]:
                    node = node[key]
                node[keys[-1]] = value
                self.manifest.write_text(json.dumps(forged))
                self.assertEqual(self.cli("verify",self.cue,self.package)[0], 2)
                self.assertEqual(self.cli("rebuild",self.package,self.root/"new.wav")[0], 2)
        self.assertFalse((self.root/"new.wav").exists())

    def test_duplicate_manifest_key_rejected(self):
        self.manifest.write_text('{"frames": false,' + self.manifest.read_text()[1:])
        self.assertEqual(self.cli("verify",self.cue,self.package)[0], 2)

    def test_relocated_gaps_without_original_sources(self):
        second = self.root / "separate"
        self.assertEqual(self.cli("export", self.inputs/"image.cue", second, "--policy", "separate")[0], 0)
        shutil.rmtree(self.inputs)
        code, text, _ = self.cli("compare-deliveries", self.package, second)
        self.assertEqual(code, 0)
        report = json.loads(text)
        self.assertTrue(report["equivalent"])
        self.assertFalse(report["delivery"]["same_output_positions"])
        self.assertEqual(report["delivery"]["relocated_frames_in_common_extent"], 9*588)
        gap = report["intervals"][1]
        self.assertEqual((gap["left"]["output"], gap["left"]["output_frame"]), ("track-01.wav", 40*588))
        self.assertEqual((gap["right"]["output"], gap["right"]["output_frame"]), ("pregap-02.wav", 0))
        self.assertEqual(gap["right"]["source"], "sound-check.wav")

    def test_different_valid_deliveries_locate_channel_and_file(self):
        second = self.root / "altered"
        path = self.inputs / "side B.wav"
        data = bytearray(path.read_bytes())
        data[-1] ^= 8
        path.write_bytes(data)
        self.assertEqual(self.cli("export", self.cue, second, "--policy","next")[0], 0)
        shutil.rmtree(self.inputs)
        code, text, _ = self.cli("compare-deliveries", self.package, second)
        self.assertEqual(code, 1)
        diag = json.loads(text)["first_pcm_difference"]
        self.assertEqual((diag["channel"], diag["disc_frame"]), ("R",61752))
        self.assertEqual((diag["right"]["output"],diag["right"]["output_frame"]),("track-02.wav",38232))
        self.assertEqual(diag["left"]["source_frame"], 32940)
        with (second/"track-02.wav").open("r+b") as f:
            f.seek(-1,2)
            f.write(bytes(1))
        code, text, err = self.cli("compare-deliveries", self.package, second)
        self.assertEqual(code, 2)
        self.assertEqual(text, "")
        self.assertIn("SHA-256 mismatch", err)

    def test_source_free_comparison_of_recorded_and_declared_silence(self):
        for name,n in [("recorded",3),("generated",2)]:
            write(self.inputs/(name+".wav"), bytes(n*588*4))
            marks = ("INDEX 00 00:00:01\nINDEX 01 00:00:02" if n==3
                     else "PREGAP 00:00:01\nINDEX 01 00:00:01")
            cue = self.inputs/(name+".cue")
            cue.write_text(f"FILE {name}.wav WAVE\nTRACK 01 AUDIO\nINDEX 01 00:00:00\n"
                           f"TRACK 02 AUDIO\n{marks}")
            self.assertEqual(self.cli("export",cue,self.root/name)[0], 0)
        shutil.rmtree(self.inputs)
        code, text, _ = self.cli("compare-deliveries",self.root/"recorded",self.root/"generated")
        report = json.loads(text)
        self.assertEqual(code, 1)
        self.assertTrue(report["audio_equal"])
        self.assertFalse(report["attribution_equal"])
        self.assertTrue(report["delivery"]["same_output_positions"])
        self.assertEqual(report["intervals"][1]["right"]["role"], "synthetic-pregap")
        self.assertIsNone(report["intervals"][1]["right"]["source"])

    def test_disguised_wav_sidecar_and_nested_output(self):
        path = self.package / "booklet.jpg"
        shutil.copyfile(self.package/"track-01.wav", path)
        self.assertIn("booklet.jpg", self.cli("verify",self.cue,self.package)[2])
        path.unlink()
        nested = self.package / "alternative"
        nested.mkdir()
        shutil.copyfile(self.package/"track-01.wav", nested/"track-03.wav")
        self.assertEqual(self.cli("verify",self.cue,self.package)[0], 2)

    def test_keep_reconstruction_outside_checked_delivery(self):
        status, _, message = self.cli("rebuild", self.package, self.package/"restored.wav")
        self.assertEqual(status, 2)
        self.assertIn("outside the delivery", message)
        self.assertFalse((self.package/"restored.wav").exists())
        self.assertEqual(self.cli("verify", self.cue, self.package)[0], 0)
