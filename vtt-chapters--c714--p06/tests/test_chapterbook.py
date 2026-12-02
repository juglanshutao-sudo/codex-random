import csv
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def audio(path, rate, frames):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", ""))
        wav.writeframes(struct.pack("<" + "h" * len(frames), *frames))


def rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source, delimiter="\t"))


class CompilerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.manifest = self.base / "book.json"
        self.out = self.base / "export"
        self.book = {"title": "Salt & iron", "tracks": ["one.wav", "two.wav", "三 #.wav"],
                     "chapters": [{"start": 0, "title": "岸"},
                                  {"start": "3/4", "title": "Foam & sand"},
                                  {"start": "3", "title": "灯"}]}
        audio(self.base / "one.wav", 2, [100, 101, 102])
        audio(self.base / "two.wav", 3, [200, 201, 202, 203])
        audio(self.base / "三 #.wav", 6, [300, 301, 302, 303, 304, 305])
        self.save()

    def save(self):
        self.manifest.write_text(json.dumps(self.book, ensure_ascii=False), encoding="utf-8")

    def cli(self, command, ok=True):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "chapterbook.py"), command,
                                 str(self.manifest), str(self.out)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0 if ok else 2, (result.stdout, result.stderr))
        return result.stdout if ok else result.stderr

    def test_mixed_rates_reopen_and_replay_exact_samples(self):
        self.assertIn("23/6 seconds", self.cli("compile"))
        self.cli("verify")
        ledger = rows(self.out / "ledger.tsv")
        chapters = {}
        for row in ledger:
            start, end = int(row["begin_frame"]), int(row["end_frame"])
            with wave.open(str(self.out / row["media"])) as wav:
                wav.setpos(start)
                data = struct.unpack("<" + "h" * (end-start), wav.readframes(end-start))
            chapters.setdefault(row["title"], []).extend(data)
        self.assertEqual(chapters, {"岸": [100, 101], "Foam & sand": [102, 200, 201, 202, 203, 300],
                                    "灯": [301, 302, 303, 304, 305]})
        self.assertEqual([r["actual_seconds"] for r in rows(self.out / "navigation.tsv")],
                         ["0", "1", "3"])

    def test_file_boundary_is_owned_once(self):
        self.book["chapters"][1]["start"] = "1.5"
        self.save()
        self.cli("compile")
        row = rows(self.out / "ledger.tsv")[1]
        self.assertEqual((row["chapter"], row["media"], row["begin_frame"]),
                         ("ch-0002", "media/reel-0002.wav", "0"))

    def test_edition_rejects_relocated_media_base(self):
        self.cli("compile")
        path = self.out / "book.smil"
        path.write_text(path.read_text().replace("<body>", '<body xml:base="relocated/">'))
        self.assertIn("xml:base", self.cli("verify", ok=False))

    def test_invalid_anchor_never_publishes_output(self):
        for t in ["0", "0.01", "-1", "nan", "4", "23/6"]:
            with self.subTest(t=t):
                self.book["chapters"][1]["start"] = t
                self.save()
                self.cli("compile", ok=False)
                self.assertFalse(self.out.exists())

    def test_existing_output_is_preserved(self):
        self.out.mkdir()
        private = self.out / "original"
        private.write_text("keep")
        self.assertIn("already exists", self.cli("compile", ok=False))
        self.assertEqual(private.read_text(), "keep")

    def audacity(self, text):
        self.book.pop("chapters", None)
        self.book["labels"] = "marks.txt"
        (self.base / "marks.txt").write_text(text, encoding="utf-8-sig")
        self.save()

    def test_audacity_regions_points_and_roundoff_at_eof(self):
        self.audacity("0\t0.75\t岸\r\n0.75\t0.75\tFoam & sand\r\n3\t3.833333\t灯\r\n")
        self.cli("compile")
        self.cli("verify")
        self.assertEqual([(r["title"], r["actual_seconds"]) for r in rows(self.out / "navigation.tsv")],
                         [("岸", "0"), ("Foam & sand", "1"), ("灯", "3")])

    def test_audacity_bad_rows_show_location(self):
        for line, phrase in [
            ("0\t0.1\tShore\n2\t2\tSky", "line 1: region must end at next label"),
            ("0\t3.9\tShore", "line 1: region must end at book end"),
            ("0\t0\tShore\n2\t1\tSky", "line 2: end precedes start"),
            ("0\t0\tShore\n\\\t100\t200", "line 2: expected standard"),
            ("0\t0\t", "line 1: expected a nonempty"),
        ]:
            with self.subTest(line=line):
                self.audacity(line)
                self.assertIn(phrase, self.cli("compile", ok=False))
                self.assertFalse(self.out.exists())

    def test_audacity_ambiguous_manifest(self):
        self.book["labels"] = "marks.txt"
        self.save()
        self.assertIn("exactly one chapter source", self.cli("compile", ok=False))

    def test_truncated_source(self):
        path = self.base / "two.wav"
        path.write_bytes(path.read_bytes()[:-1])
        self.assertIn("incomplete", self.cli("compile", ok=False))
        self.assertFalse(self.out.exists())

    def test_edited_navigation_and_ledger(self):
        self.cli("compile")
        for name in ["ledger.tsv", "navigation.tsv"]:
            with self.subTest(name=name):
                path = self.out / name
                original = path.read_bytes()
                path.write_bytes(original.replace(b"ch-0001", b"ch-0999"))
                self.assertIn(name.split(".")[0], self.cli("verify", ok=False))
                path.write_bytes(original)

    def test_edited_media_and_smil(self):
        self.cli("compile")
        wav = self.out / "media" / "reel-0001.wav"
        original = wav.read_bytes()
        wav.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        self.assertIn("content differs", self.cli("verify", ok=False))
        wav.write_bytes(original)
        path = self.out / "book.smil"
        tree = ET.parse(path)
        clip = tree.find(".//audio")
        clip.set("clip-end", "npt=0.500000000s")
        tree.write(path, encoding="utf-8")
        self.assertIn("wrong frame", self.cli("verify", ok=False))


if __name__ == "__main__":
    unittest.main()
