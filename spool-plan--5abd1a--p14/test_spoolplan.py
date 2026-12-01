import shutil
import wave
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as Q
from pathlib import Path

import spoolplan as sp


ROOT = Path(__file__).resolve().parent
SHEET = ROOT / "examples/four-cues.tsv"
WAV = ROOT / "examples/four-cues.wav"


class ChapterTests(unittest.TestCase):
    def test_timestamps_and_half_ticks(self):
        for text, want in [("30@30000/1001", Q(1001,1000)), ("39961@24000", Q(39961,24000)),
                           ("24:59:59.01", Q(8999901,100)), ("1/8", Q(1,8))]:
            self.assertEqual(sp.timestamp(text), want)
        for text in ["00:60:00", "1@0", "-0.1", "nan", "12 frames", "1/0", "1@00/0"]:
            with self.assertRaises(ValueError, msg=text):
                sp.timestamp(text)
        self.assertEqual(sp.label_time(Q(1999999,2000000)), "1.000000")

    def test_invalid_cues(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.tsv"
            for cues in ["", "1\tIntro", "0\tA\n0\tB", "0\tA\n83171/24000\tEnd",
                         "0\tA\n0.00000001\tB", "0\tA\textra"]:
                path.write_text("start\ttitle\n" + cues + "\n")
                with self.assertRaises(sp.PlanError, msg=cues):
                    sp.plan(path, sp.inspect_master(WAV))

    def test_master_and_trailing_backslash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            truncated = root / "cut.wav"
            truncated.write_bytes(WAV.read_bytes()[:48044])
            with self.assertRaisesRegex(sp.PlanError, "166342 PCM bytes, read 48000"):
                sp.inspect_master(truncated)
            master = sp.inspect_master(WAV)
            sheet = root / "edit.tsv"
            sheet.write_text("start\ttitle\n0\t#;=\\ 漢字\n0.0000005\tnext\\\n")
            rows = sp.plan(sheet, master)
            bundle = root / "end-slash"
            sp.compile_plan(rows, WAV, master, bundle)
            self.assertEqual(sp.probe_rows(bundle / "episode.mka")[-1].title, "next\\")
            sheet.write_text("start\ttitle\n0\tinterior\\\n1\tlast\n")
            with self.assertRaisesRegex(sp.PlanError, "chapter 1: FFmetadata"):
                sp.plan(sheet, master)
            new_wav = root / "replaced.wav"
            data = bytearray(WAV.read_bytes())
            data[-2] ^= 128
            new_wav.write_bytes(data)
            with self.assertRaisesRegex(sp.PlanError, "PCM content differs"):
                sp.audit(rows, sp.inspect_master(new_wav), bundle)

    def test_sidecar_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            master = sp.inspect_master(WAV)
            rows = sp.plan(SHEET, master)
            bundle = root / "book"
            sp.compile_plan(rows, WAV, master, bundle)
            path = bundle / "podcast.json"
            original = path.read_text()
            for old, new, error in [("1.001000", "1.001001", "chapter 1 end"),
                                    ("1.001000", '"1.001000"', "must be a nonnegative JSON number"),
                                    ("1.2.0", "0.2.0", "expected a version"),
                                    ('"title":', '"title":"wrong","title":', "duplicate JSON key"),
                                    ("0.000000", "false", "must be a nonnegative JSON number")]:
                path.write_text(original.replace(old, new, 1))
                with self.assertRaisesRegex(sp.PlanError, error):
                    sp.audit(rows, master, bundle)
            # Long program, no large synthetic audio required for this timebase-only fixture.
            edge = Q(1999999, 2000000) + 3600 * 17
            linear = [sp.Chapter('A "quote" / 海', Q(0), edge), sp.Chapter("B", edge, edge + 1)]
            path.write_text(sp.podcast_text(linear))
            self.assertEqual(sp.podcast_rows(path)[1].start, 17 * 3600 + 1)
            self.assertEqual(sp.podcast_rows(path)[0].title, linear[0].title)
            label = root / "labels.txt"
            label.write_text("0/1\t1/1\tTitle")
            with self.assertRaisesRegex(sp.PlanError, "decimal seconds"):
                sp.labels(label)

    def test_pcm_stream_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for width in (1, 2, 3, 4):
                path = root / f"{width}.wav"
                with wave.open(str(path), "wb") as wav:
                    wav.setparams((2, width, 44100, 0, "NONE", ""))
                    wav.writeframes(bytes((i * 37 + 19) % 256 for i in range(2 * width * 176400)))
                master = sp.inspect_master(path)
                rows = sp.plan(SHEET, master)
                report = sp.compile_plan(rows, path, master, root / f"bundle-{width}")
                self.assertEqual(report["audio"]["pcm_sha256"], master.digest)

    def test_real_files_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "book"
            def run(action):
                return subprocess.run([sys.executable, ROOT / "spoolplan.py", action, SHEET, WAV, bundle], capture_output=True)
            self.assertEqual(run("compile").returncode, 0)
            self.assertEqual(run("audit").returncode, 0)
            self.assertEqual(run("compile").returncode, 2)
            labels = bundle / "labels.txt"
            original = labels.read_text()
            labels.write_text(original.replace("1.001000", "1.001001", 1))
            result = run("audit")
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"chapter 1 end", result.stderr)
            labels.write_text(original)
            shutil.copyfile(WAV, bundle / "episode.mka")
            self.assertEqual(run("audit").returncode, 2)


if __name__ == "__main__":
    unittest.main()
