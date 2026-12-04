"""Additional export boundary checks. Use in the project root with FFmpeg on PATH."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "examples/narrated.epub"
NEW = ROOT / "examples/revised.epub"


def rebuild(source, target, changes):
    with ZipFile(source) as original, ZipFile(target, "w") as z:
        for entry in original.infolist():
            value = changes.pop(entry.filename, original.read(entry))
            z.writestr(entry, value)
        for name, value in changes.items():
            z.writestr(name, value)


class Boundaries(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.tmp = Path(work.name)
        self.out = self.tmp / "out"

    def export(self, old=OLD, new=NEW):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(ROOT / "retake.py"),
                str(old),
                str(new),
                str(self.out),
                "--foliate-clips",
            ],
            text=True,
            capture_output=True,
        )

    def test_unmanifested_duplicate_in_revised_is_rejected(self):
        with ZipFile(OLD) as z:
            original = z.read("EPUB/track1.mp3")
        text = self.tmp / "revised.epub"
        rebuild(NEW, text, {"EPUB/extra.dat": original})
        result = self.export(new=text)
        self.assertEqual(result.returncode, 2)
        self.assertIn("副本", result.stderr)
        self.assertFalse(self.out.exists())

    def test_end_beyond_decoded_media_is_rejected(self):
        old = self.tmp / "ranges.epub"
        with ZipFile(OLD) as z:
            smil = z.read("EPUB/sync1.smil")
        self.assertIn(b"00:00:12.675", smil)
        rebuild(OLD, old, {"EPUB/sync1.smil": smil.replace(b"00:00:12.675", b"00:01:12.675")})
        result = self.export(old=old)
        self.assertEqual(result.returncode, 2)
        self.assertIn("裁点", result.stderr)
        self.assertFalse(self.out.exists())

    def test_stereo_aac_fractional_start_and_end(self):
        old = self.tmp / "stereo.epub"
        track = self.tmp / "stereo.m4a"
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "aevalsrc=0.1*sin(2*PI*301*t)|0.2*sin(2*PI*407*t):s=44100:d=13",
                "-c:a",
                "aac",
                str(track),
            ],
            check=True,
        )
        with ZipFile(OLD) as z:
            opf = z.read("EPUB/book.opf")
            smil = z.read("EPUB/sync1.smil")
        opf = opf.replace(
            b'href="track1.mp3" media-type="audio/mpeg"', b'href="track1.m4a" media-type="audio/mp4"'
        )
        smil = smil.replace(b"track1.mp3", b"track1.m4a").replace(b"00:00:00.905", b"00:00:00.90501")
        rebuild(
            OLD, old, {"EPUB/book.opf": opf, "EPUB/sync1.smil": smil, "EPUB/track1.m4a": track.read_bytes()}
        )
        result = self.export(old=old)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads((self.out / "report.json").read_text())
        first, second = [s["export_clip"] for s in report["segments"] if s["clips"]][:2]
        self.assertEqual(
            (first["sample_rate"], first["stop_sample"], second["first_sample"]), (44100, 39911, 39911)
        )
        with ZipFile(self.out / "draft.epub") as z:
            mp3 = self.tmp / "actual.mp3"
            mp3.write_bytes(z.read(first["audio"]))
        info = json.loads(
            subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", mp3])
        )
        self.assertEqual((info["streams"][0]["channels"], info["streams"][0]["sample_rate"]), (2, "44100"))

    def test_unknown_tail_is_physically_excluded(self):
        raw = self.tmp / "long.mp3"
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=16000:duration=5",
                "-c:a",
                "libmp3lame",
                raw,
            ],
            check=True,
        )
        extended = self.tmp / "long.epub"
        rebuild(OLD, extended, {"EPUB/track2.mp3": raw.read_bytes()})
        result = self.export(old=extended)
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(self.out / "draft.epub") as z:
            self.assertFalse(any(z.read(n) == raw.read_bytes() for n in z.namelist()))
        rows = json.loads((self.out / "report.json").read_text())["segments"]
        self.assertTrue(all(r["export_clip"]["mode"] == "isolated" for r in rows if r["clips"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
