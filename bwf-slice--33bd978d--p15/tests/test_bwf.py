import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "examples/foley-reel.wav"


def chunk(tag, body):
    return tag + struct.pack("<I", len(body)) + body + (b"\x55" if len(body) % 2 else b"")


def make(positions=(5, 1, 1, 2), ref=(1 << 32) - 1, fmt=None, data=b"12345"):
    markers = b"".join(struct.pack("<II4sIII", i, 0, b"data", 0, 0, p) for i, p in enumerate(positions))
    labels = [chunk(b"labl", struct.pack("<I", i) + f"take {i}".encode() + b"\0") for i in range(len(positions))]
    bext = bytearray(602)
    struct.pack_into("<QH", bext, 338, ref, 2)
    bext[348:412] = b"U" * 64
    struct.pack_into("<5h", bext, 412, -2300, 550, -170, -1600, -990)
    body = b"WAVE" + chunk(b"JUNK", b"odd") + chunk(b"bext", bext)
    body += chunk(b"fmt ", fmt or struct.pack("<HHIIHH", 1, 1, 8000, 8000, 1, 8))
    body += chunk(b"data", data) + chunk(b"cue ", struct.pack("<I", len(positions)) + markers)
    body += chunk(b"LIST", b"adtl" + b"".join(labels))
    return b"RIFF" + struct.pack("<I", len(body)) + body


class TestBwf(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base/"source.wav"
        self.out = self.base/"batch"
        self.joined = self.base/"restored.wav"
        self.source.write_bytes(make())

    def cli(self, *args, expected=0):
        res = subprocess.run([sys.executable, ROOT/"bwfslice.py", *args], text=True, capture_output=True)
        self.assertEqual(res.returncode, expected, res.stderr)
        if expected:
            self.assertNotIn("Traceback", res.stderr)
            return res.stderr
        return json.loads(res.stdout)

    def test_round_trip_restores_nonzero_padding_post_data_cues_and_unknown_chunk(self):
        self.cli("split", self.source, self.out)
        self.assertEqual(self.cli("verify", self.out)["verified_frames"], 5)
        self.cli("join", self.out, self.joined)
        self.assertEqual(self.joined.read_bytes(), self.source.read_bytes())

    def test_cues_sorted_grouped_at_same_frame_and_eof_retained(self):
        self.cli("split", self.source, self.out)
        m = json.loads((self.out/"manifest.json").read_text())
        self.assertEqual([s["start"] for s in m["segments"]], [0, 1, 2])
        self.assertEqual([s["time_reference"] for s in m["segments"]], ["4294967295","4294967296","4294967297"])
        self.assertEqual(m["segments"][1]["cues"], [{"id":1,"label":"take 1"},{"id":2,"label":"take 2"}])
        self.assertEqual(m["markers"][-1], {"frame":5,"cues":[{"id":0,"label":"take 0"}]})
        self.assertEqual(m["segments"][0]["cues"], [])

    def test_v2_segment_does_not_claim_whole_reel_loudness_or_umid(self):
        self.cli("split", self.source, self.out)
        raw = (self.out/"take-0001.wav").read_bytes()
        b = raw.index(b"bext") + 8
        self.assertEqual(raw[b+348:b+412], bytes(64))
        self.assertEqual(struct.unpack_from("<5H",raw,b+412), (32767,)*5)

    def test_duplicate_destinations_preserve_data(self):
        self.cli("split", self.source, self.out)
        self.cli("split", self.source, self.out, expected=2)
        self.joined.write_bytes(b"another file")
        self.cli("join", self.out, self.joined, expected=2)
        self.assertEqual(self.joined.read_bytes(), b"another file")

    def test_unsupported_and_malformed_sources_leave_no_output(self):
        for raw in (make(ref=(1 << 64) - 1), make(positions=(6,)), make(positions=()),
                    make()[:-1], make(fmt=struct.pack("<HHIIHH",3,1,8000,32000,4,32))):
            with self.subTest(raw=raw[:12]):
                self.source.write_bytes(raw)
                self.cli("split", self.source, self.out, expected=2)
                self.assertFalse(self.out.exists())

    def test_manifest_and_bext_integrity(self):
        self.cli("split", self.source, self.out)
        path = self.out/"manifest.json"
        raw = path.read_text()
        for field in ("markers", "cues", "file"):
            m = json.loads(raw)
            if field == "markers":
                m["markers"][0]["frame"] = 789
            elif field == "cues":
                m["segments"][1]["cues"] = [{"id": 999, "label": "incorrect"}]
            else:
                m["segments"][0]["file"] = "../source.wav"
            path.write_text(json.dumps(m))
            self.cli("verify", self.out, expected=2)
        path.write_text(raw)
        part = self.out/"take-0001.wav"
        segment = bytearray(part.read_bytes())
        segment[segment.index(b"bext")+8] ^= 1
        part.write_bytes(segment)
        self.assertIn("metadata", self.cli("verify", self.out, expected=2))

    def test_corrupt_audio_or_missing_segment_never_publishes_join(self):
        self.cli("split", REAL, self.out)
        part = self.out/"take-0002.wav"
        segment = bytearray(part.read_bytes())
        segment[-2] ^= 1
        part.write_bytes(segment)
        self.assertIn("checksum", self.cli("join", self.out, self.joined, expected=2))
        self.assertFalse(self.joined.exists())
        part.unlink()
        self.cli("verify", self.out, expected=2)

    def test_refuses_linked_part(self):
        self.cli("split", self.source, self.out)
        part = self.out/"take-0001.wav"
        other = self.base/"linked.wav"
        part.rename(other)
        part.symlink_to(other)
        self.cli("verify", self.out, expected=2)

    def test_extensible_pcm_keeps_interleaving_precision_and_channel_mask(self):
        subformat = bytes.fromhex("0100000000001000800000aa00389b71")
        fmt = struct.pack("<HHIIHHHHI",65534,3,48000,432000,9,24,22,20,7) + subformat
        pcm = bytes(range(45))
        self.source.write_bytes(make(fmt=fmt,data=pcm))
        m = self.cli("inspect",self.source)
        self.assertEqual((m["frames"],m["valid_bits"],m["channel_mask_hex"]), (5,20,"0x00000007"))
        self.cli("split", self.source, self.out)
        self.cli("join",self.out,self.joined)
        self.assertEqual(self.joined.read_bytes(),self.source.read_bytes())
        for offset, value in ((24,3),(18,25),(20,1),(16,5)):
            wrong = bytearray(fmt)
            wrong[offset] = value
            self.source.write_bytes(make(fmt=wrong, data=pcm))
            self.cli("inspect", self.source, expected=2)
