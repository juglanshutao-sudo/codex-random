"""Real libopus streams and small page-layout variations of those same packets."""
import io
import json
import struct
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from baseline import baseline
from milepost import AuditError, audit, checksum, pages

ROOT = Path(__file__).resolve().parent
EX = ROOT / "examples"


def pack(page):
    header = struct.pack("<4sBBqIIIB", b"OggS", 0, page.flags, page.granule, page.serial,
                         page.seq, 0, len(page.laces))
    raw = bytearray(header + page.laces + page.body)
    struct.pack_into("<I", raw, 22, checksum(raw))
    return bytes(raw)


def inspect(items):
    return audit(io.BytesIO(b"".join(map(pack, items))))["links"][0]


class ClockTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (EX / "bell.opus").open("rb") as src:
            cls.bell = list(pages(src))

    def test_decoded_oracle_and_concatenation(self):
        oracle = baseline(EX)
        with (EX / "dialogue.opus").open("rb") as stream:
            report = audit(stream)
        self.assertEqual(report["total_samples"], 18721)
        for link, reference in zip(report["links"], oracle, strict=True):
            self.assertEqual(link["playable_samples"], reference["decoded_samples"])
            self.assertEqual(link["playable_samples"], link["packet_samples"] - link["pre_skip"] - link["end_trim"])
            self.assertEqual(link["byte_end"] - link["byte_start"], (EX / (reference["link"] + ".opus")).stat().st_size)
        self.assertEqual(report["links"][0]["end_sample"], report["links"][1]["start_sample"])

    def test_split_first_audio_packet(self):
        head, tags, audio, *rest = self.bell
        self.assertEqual(audio.laces[0], 255)
        first = replace(audio, laces=audio.laces[:1], body=audio.body[:255], granule=-1)
        last = replace(audio, laces=audio.laces[1:], body=audio.body[255:], flags=1, seq=3)
        rearranged = [head, tags, first, last, *(replace(p, seq=p.seq + 1) for p in rest)]
        self.assertEqual(inspect(rearranged)["playable_samples"], 6577)
        with self.assertRaisesRegex(AuditError, "continuation"):
            inspect([head, tags, first, replace(last, flags=0)])

    def test_crop_origin(self):
        result = inspect([*self.bell[:2], *(replace(p, granule=p.granule + 9876) for p in self.bell[2:])])
        self.assertEqual(result["first_granule_origin"], 9876)
        self.assertEqual(result["playable_samples"], 6577)

    def test_single_page_trim_and_crop(self):
        head, tags, audio = self.bell[:3]
        for granule, origin, expected in [(600, 0, 288), (2900, 20, 2568), (312, 0, 0)]:
            with self.subTest(granule=granule):
                link = inspect([head, tags, replace(audio, granule=granule, flags=4)])
                self.assertEqual((link["first_granule_origin"], link["playable_samples"]), (origin, expected))

    def test_invalid_timeline(self):
        head, tags, first, middle, end = self.bell
        cases = [
            ([head, tags, replace(first, granule=2879)], "disagrees"),
            ([head, tags, first, replace(middle, granule=5761)], "disagrees"),
            ([head, tags, first, middle, replace(end, granule=5759)], "EOS granule"),
            ([head, tags, replace(first, flags=4, granule=311)], "pre-skip"),
            (self.bell[:-1], "missing EOS"),
        ]
        for items, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(AuditError, error):
                inspect(items)

    def test_invalid_packet(self):
        head, tags, first = self.bell[:3]
        with self.assertRaisesRegex(AuditError, "packet framing"):
            inspect([head, tags, replace(first, laces=bytes([1]), body=bytes([3]))])

    def test_cli_export_and_corruption(self):
        result = subprocess.check_output([sys.executable, ROOT / "milepost.py", "--json", EX / "dialogue.opus"])
        self.assertEqual(json.loads(result), json.loads((ROOT / "evidence/dialogue.json").read_text()))
        broken = bytearray((EX / "bell.opus").read_bytes())
        broken[-1] ^= 1
        with self.assertRaisesRegex(AuditError, "CRC"):
            audit(io.BytesIO(broken))


if __name__ == "__main__":
    unittest.main()
