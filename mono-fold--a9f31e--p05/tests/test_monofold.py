"""Run from project root with python -m unittest discover -s tests -v."""
from pathlib import Path
from unittest.mock import patch
import hashlib
import contextlib
import io
import json
import tempfile
import unittest
import wave
import numpy as np
import monofold as mf

ROOT = Path(__file__).resolve().parents[1]


def write_pcm(path, values, rate=1000, width=2):
    ints = np.asarray(values, dtype=np.int64)
    if width == 1:
        raw = (ints + 128).astype("u1").tobytes()
    elif width == 3:
        raw = (ints[:,:,None] >> np.array([0,8,16])).astype("u1").tobytes()
    else:
        raw = ints.astype(f"<i{width}").tobytes()
    with wave.open(str(path), "wb") as writer:
        writer.setparams((ints.shape[1], width, rate, len(ints), "NONE", ""))
        writer.writeframes(raw)


class FoldTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.source = ROOT / "examples/session.wav"

    def invoke(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()):
            mf.main(list(map(str,argv)))

    def error(self, *args):
        with self.assertRaises(SystemExit) as ex, contextlib.redirect_stderr(io.StringIO()):
            self.invoke(*args)
        self.assertEqual(ex.exception.code, 2)

    def test_truth_and_real_control(self):
        report = mf.scan(self.source, 100, 200, 6, -60)
        self.assertEqual([(e["start_s"],e["end_s"]) for e in report["events"]],[(2.,3.)])
        self.assertTrue(report["events"][0]["worst_window"]["complete_null"])
        self.assertEqual(mf.scan(ROOT/"examples/robin.wav",100,200,6,-60)["events"],[])

    def test_preview_exact_signal_and_event_padding(self):
        report, wav = self.path/"r.json", self.path/"listen.wav"
        self.invoke("scan",self.source,"-o",report)
        self.invoke("listen",self.source,"--report",report,"--event",1,"--pad",.125,"-o",wav)
        with wave.open(str(wav)) as w:
            self.assertEqual((w.getnframes(),w.getnchannels(),w.getframerate()), (20000,1,16000))
            heard = np.frombuffer(w.readframes(20000),"<i2")
        with wave.open(str(self.source)) as src:
            src.setpos(30000)
            original = np.frombuffer(src.readframes(20000),"<i2").reshape(-1,2)
        np.testing.assert_array_equal(heard, np.rint(original.mean(axis=1)).astype("<i2"))
        self.assertFalse(heard[2000:-2000].any())
        self.assertTrue(heard[:2000].any())

    def test_pcm_widths_and_final_partial_window(self):
        for width in (1,2,3,4):
            with self.subTest(width=width):
                wav = self.path/"width.wav"
                amplitude = (1 << (8*width-1)) // 2
                x = np.where(np.arange(231)%2==0, amplitude, -amplitude)
                write_pcm(wav, np.column_stack((x,-x)), width=width)
                report = mf.scan(wav,100,200,6,-60)
                self.assertEqual(report["events"][0]["end_frame"],231)
                self.assertTrue(report["events"][0]["worst_window"]["complete_null"])
                self.assertAlmostEqual(report["events"][0]["worst_window"]["side_dbfs"],-6.0206,places=3)

    def test_silent_imbalanced_dc_and_short_spikes(self):
        t = np.arange(1000)
        x = np.rint(np.sin(t * .17)*10000)
        tests = [
            (x*0, x*0), (x, x*0), (x, -.1*x), (x*.0001,-x*.0001),
            (x+8000, x-8000), (x, np.where(t<100,-x,x))]
        for l,r in tests:
            path = self.path/"control.wav"
            write_pcm(path,np.column_stack((l,r)))
            self.assertEqual(mf.scan(path,100,200,6,-60)["events"],[])

    def test_malformed_inputs_preserve_existing_output(self):
        report, out = self.path/"r.json", self.path/"out.wav"
        self.invoke("scan",self.source,"-o",report)
        self.error("listen",ROOT/"examples/robin.wav","--report",report,"--event",1,"-o",out)
        self.error("listen",self.source,"--report",report,"--event",2,"-o",out)
        self.error("listen",self.source,"--start",2,"--end",9,"-o",out)
        self.assertFalse(out.exists())
        data = json.loads(report.read_text())
        data["events"][0]["start_frame"] = -2
        report.write_text(json.dumps(data))
        self.error("listen",self.source,"--report",report,"--event",1,"-o",out)
        bad = self.path/"truncated.wav"
        bad.write_bytes(self.source.read_bytes()[:-3000])
        out.write_bytes(b"existing")
        self.error("scan",bad,"-o",out,"--force")
        self.assertEqual(out.read_bytes(), b"existing")
        self.error("scan",self.source,"-o",out)
        self.assertEqual(out.read_bytes(), b"existing")
        self.error("scan",self.source,"-o",self.source,"--force")

    def test_report_tracks_open_recording_after_atomic_save(self):
        path = self.path / "program.wav"
        path.write_bytes(self.source.read_bytes())
        original_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        silence = self.path / "new.wav"
        write_pcm(silence, np.zeros((64000, 2)), rate=16000)
        read = mf.samples

        def replace_during_read(stream, count):
            if silence.exists():
                silence.replace(path)
            return read(stream, count)

        with patch.object(mf, "samples", replace_during_read):
            report = mf.scan(path, 100, 200, 6, -60)
        self.assertEqual(report["sha256"], original_hash)
        report_file = self.path / "scan.json"
        report_file.write_text(json.dumps(report))
        self.error("listen", path, "--report", report_file, "--event", 1,
                   "-o", self.path / "wrong.wav")

    def test_audition_uses_the_open_file_when_input_path_is_replaced(self):
        path = self.path / "program.wav"
        path.write_bytes(self.source.read_bytes())
        report, clip = self.path/"report.json", self.path/"clip.wav"
        self.invoke("scan", path, "-o", report)
        silence = self.path / "silence.wav"
        write_pcm(silence, np.zeros((64000, 2)), rate=16000)
        verify = mf.report_range

        def replace_then_verify(*args):
            silence.replace(path)
            return verify(*args)

        with patch.object(mf, "report_range", replace_then_verify):
            self.invoke("listen", path, "--report", report, "--event", 1,
                        "--pad", .125, "-o", clip)
        with wave.open(str(clip)) as recorded:
            pcm = np.frombuffer(recorded.readframes(recorded.getnframes()), "<i2")
        self.assertTrue(pcm[:2000].any())
        self.assertFalse(pcm[2000:-2000].any())
        self.error("listen", path, "--report", report, "--event", 1, "-o", self.path/"next.wav")

    def test_band_detects_a_masked_antiphase_component(self):
        rate = 8000
        t = np.arange(rate) / rate
        center = 12000 * np.sin(2 * np.pi * 200 * t)
        side = 3000 * np.sin(2 * np.pi * 1400 * t)
        path = self.path / "masked.wav"
        write_pcm(path, np.rint(np.column_stack((center + side, center - side))), rate)
        self.assertFalse(mf.scan(path, 100, 200, 6, -60)["events"])
        focused = mf.scan(path, 100, 200, 6, -60, band=(1200, 1600))
        self.assertEqual([(e["start_frame"], e["end_frame"]) for e in focused["events"]], [(0, rate)])
        self.assertFalse(mf.scan(path, 100, 200, 6, -60, band=(100, 300))["events"])
        with self.assertRaises(mf.AudioError):
            mf.scan(path, 100, 200, 6, -60, band=(4000, 5000))

    def test_manual_noninteger_preview(self):
        out = self.path/"clip.wav"
        self.invoke("listen",self.source,"--start",.125,"--end",.3105,"-o",out)
        with wave.open(str(out)) as w:
            self.assertEqual(w.getnframes(),2968)
