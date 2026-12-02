"""Public-process and independent wire checks. Run with python -m unittest -v."""
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

from examples.make_fixture import chunk, fixture

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "runfold.py"


def chunks(buf, offset=12):
    parts = []
    while offset < len(buf):
        tag, n = struct.unpack_from("<4sI", buf, offset)
        end = offset + 8 + n + n % 2
        parts.append((tag, buf[offset:end]))
        offset = end
    return parts


def riff(parts):
    return chunk(b"RIFF", b"WAVE" + b"".join(p for _, p in parts))


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.wav = self.dir / "input.wav"
        self.wav.write_bytes(fixture())
        self.sheet = self.dir / "sheet.json"
        self.out = self.dir / "result.wav"

    def cli(self, *args, error=False):
        p = subprocess.run([sys.executable, CLI, *map(str, args)], capture_output=True, check=False)
        self.assertEqual(p.returncode, 2 if error else 0, (p.stdout, p.stderr))
        if error:
            self.assertNotIn(b"Traceback", p.stderr)
            return p.stderr.decode()
        return json.loads(p.stdout)

    def export(self):
        return self.cli("export", self.wav)

    def write(self, sheet):
        self.sheet.write_text(json.dumps(sheet), encoding="utf-8")

    def test_normal_reopen_and_wire_identity(self):
        self.assertEqual(self.wav.read_bytes(), (ROOT / "examples/reel.wav").read_bytes())
        self.assertEqual(self.export(), json.loads((ROOT / "examples/original.json").read_bytes()))
        sheet = ROOT / "examples/reviewed.json"
        diff = self.cli("diff", self.wav, sheet)
        self.assertEqual([c["id"] for c in diff["changes"]], [12, 44])
        result = self.cli("apply", self.wav, sheet, self.out)
        self.assertEqual(result["changed_cues"], 2)
        self.assertEqual(self.cli("inspect", self.out)["cues"], json.loads(sheet.read_bytes())["cues"])
        old, new = [chunks(p.read_bytes()) for p in (self.wav, self.out)]
        self.assertEqual([k for k, _ in old], [k for k, _ in new])
        for (tag, a), (_, b) in zip(old, new):
            if tag == b"LIST" and a[8:12] == b"adtl":
                before, after = [chunks(raw[12:], 0) for raw in (a, b)]
                self.assertEqual([x for x in before if x[0] != b"labl"],
                                 [x for x in after if x[0] != b"labl"])
            elif tag != b"cue ":
                self.assertEqual(a, b, tag)
        with wave.open(str(self.out)) as reopened:
            self.assertEqual((reopened.getnframes(), reopened.getnchannels()), (32000, 2))
        self.assertEqual(self.wav.read_bytes(), fixture())

    def test_roundtrip_and_reordered_sheet(self):
        s = self.export()
        s["cues"].reverse()
        self.write(s)
        self.cli("apply", self.wav, self.sheet, self.out)
        self.assertEqual(self.out.read_bytes(), self.wav.read_bytes())

    def test_add_cue_to_plain_wave(self):
        self.wav.write_bytes(riff([x for x in chunks(fixture())
                                   if x[0] != b"cue " and x[1][8:12] != b"adtl"]))
        s = self.export()
        s["cues"].append({"id": 0, "frame": 31999, "label": "Café"})
        self.write(s)
        self.cli("apply", self.wav, self.sheet, self.out)
        self.assertEqual(self.cli("export", self.out)["cues"], s["cues"])

    def test_empty_and_absent_labels(self):
        s = self.export()
        s["cues"][0]["label"] = None
        s["cues"][1]["label"] = ""
        self.write(s)
        self.cli("apply", self.wav, self.sheet, self.out)
        self.assertEqual(self.cli("export", self.out)["cues"], s["cues"])

    def test_bad_sheets_leave_no_output(self):
        for scenario in ("stale", "past_end", "region_end", "duplicate", "missing", "bool", "unicode", "nul"):
            with self.subTest(scenario=scenario):
                s = self.export()
                a, b, _ = s["cues"]
                if scenario == "stale": s["source_sha256"] = "1" * 64
                if scenario == "past_end": a["frame"] = 32000
                if scenario == "region_end": b["frame"] = 31999
                if scenario == "duplicate": b["id"] = a["id"]
                if scenario == "missing": s["cues"].pop()
                if scenario == "bool": a["id"] = True
                if scenario == "unicode": a["label"] = "海"
                if scenario == "nul": a["label"] = "a\0b"
                self.write(s)
                self.cli("apply", self.wav, self.sheet, self.out, error=True)
                self.assertFalse(self.out.exists())
                self.assertEqual(list(self.dir.glob(".runfold-*")), [])

    def test_malformed_wave_and_orphan(self):
        for bad in (fixture()[:-1], b"RF64" + fixture()[4:],
                    riff(chunks(fixture()) + [(b"LIST", chunk(b"LIST", b"adtl" + chunk(b"labl", struct.pack("<I", 99) + b"X\0")))])):
            self.wav.write_bytes(bad)
            self.cli("inspect", self.wav, error=True)

    def test_no_clobber_and_source_alias(self):
        self.write(self.export())
        self.out.write_bytes(b"keep")
        self.cli("apply", self.wav, self.sheet, self.out, error=True)
        self.assertEqual(self.out.read_bytes(), b"keep")
        self.cli("apply", self.wav, self.sheet, self.wav, error=True)
        self.assertEqual(self.wav.read_bytes(), fixture())
        alias = self.dir / "dangling"
        alias.symlink_to(self.dir / "absent")
        self.cli("export", self.wav, "-o", alias, error=True)
        self.assertTrue(alias.is_symlink())

    def test_duplicate_json_key(self):
        self.sheet.write_text('{"schema":1,"schema":2}')
        self.assertIn("duplicate JSON key", self.cli("diff", self.wav, self.sheet, error=True))

    @unittest.skipUnless(shutil.which("ffprobe"), "optional FFmpeg cross-reader")
    def test_ffprobe_labels_and_frames(self):
        self.cli("apply", self.wav, ROOT / "examples/reviewed.json", self.out)
        p = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                     "chapter=id,start:chapter_tags=title", "-of", "json", self.out])
        observed = [(c["id"], c["start"], c["tags"]["title"]) for c in json.loads(p)["chapters"]]
        self.assertEqual(observed, [(7, 0, "Roll in"), (12, 8200, "Interviewer introduction"),
                                    (44, 24000, "Room tone")])


if __name__ == "__main__":
    unittest.main()
