"""Real libopus streams and small page-layout variations of those same packets."""
import io
import json
import struct
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from verify_programme import verify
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
        witnesses = audit(io.BytesIO(b"".join(map(pack, rearranged))), [0])["locations"][0]
        self.assertEqual((witnesses["first_page"]["seq"], witnesses["last_page"]["seq"]), (2, 3))
        self.assertEqual((witnesses["packet"], witnesses["offset_in_packet"]), (1, 312))
        with self.assertRaisesRegex(AuditError, "continuation"):
            inspect([head, tags, first, replace(last, flags=0)])

    def test_boundary_locations_and_eof(self):
        samples = [6577, 6576, 18720, 18721, 0, 6577]
        raw = (EX / "dialogue.opus").read_bytes()
        locations = audit(io.BytesIO(raw), samples)["locations"]
        self.assertEqual([loc["sample"] for loc in locations], samples)
        self.assertEqual(locations[0], locations[-1])
        for i, link, offset in [(0, 2, 0), (1, 1, 6576), (2, 2, 12143), (4, 1, 0)]:
            loc = locations[i]
            self.assertEqual((loc["link"], loc["link_offset"]), (link, offset))
            self.assertEqual(loc["granule_index"], 312 + offset)
            for key in ("first_page", "last_page"):
                witness = loc[key]
                [page] = pages(io.BytesIO(raw[witness["byte_start"]:witness["byte_end"]]))
                self.assertEqual(page.seq, witness["seq"])
                self.assertEqual(f"{page.serial:08x}", loc["serial"])
        self.assertEqual(locations[3], {"kind":"end", "sample":18721, "byte_end":len(raw)})
        for sample in [-1, 18722]:
            with self.assertRaises(AuditError):
                audit(io.BytesIO(raw), [sample])

    def test_crop_origin(self):
        result = inspect([*self.bell[:2], *(replace(p, granule=p.granule + 9876) for p in self.bell[2:])])
        self.assertEqual(result["first_granule_origin"], 9876)
        self.assertEqual(result["playable_samples"], 6577)

    def test_lookup_with_long_preskip_crop_and_empty_link(self):
        header, tags, first, middle, end = self.bell
        payload = bytearray(header.body)
        struct.pack_into("<H", payload, 10, 3000)
        changed = [replace(header, body=bytes(payload)), tags]
        changed += [replace(p, granule=p.granule + 45000) for p in (first, middle, end)]
        report = audit(io.BytesIO(b"".join(map(pack, changed))), [0, 839, 840, 3889])
        a, b, c, eof = report["locations"]
        self.assertEqual((a["first_page"]["seq"], a["offset_in_packet"], a["granule_index"]), (3, 120, 48000))
        self.assertEqual((b["packet"], b["offset_in_packet"], c["packet"], c["offset_in_packet"]), (4, 959, 5, 0))
        self.assertEqual(eof["kind"], "end")
        empty = [replace(p, serial=99) for p in (header, tags, replace(first, flags=4, granule=312))]
        raw = b"".join(map(pack, empty + self.bell))
        self.assertEqual(audit(io.BytesIO(raw), [0])["locations"][0]["link"], 2)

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

    def test_family_one_three_link_pcm_oracle(self):
        oracle = verify(EX / "programme.opus")
        self.assertEqual([item["decoded_samples"] for item in oracle], [6577, 12144, 9863])
        self.assertEqual([item["channels"] for item in oracle], [1, 2, 6])
        with (EX / "programme.opus").open("rb") as stream:
            report = audit(stream, [18720, 18721, 28583, 28584])
        self.assertEqual(report, json.loads((ROOT / "evidence/programme.json").read_text()))
        self.assertEqual(report["links"][-1]["channel_mapping"]["streams"], 4)
        self.assertEqual(report["links"][-1]["channel_mapping"]["coupled"], 2)
        self.assertEqual(report["locations"][1]["link_offset"], 0)
        self.assertEqual(report["locations"][2]["link_offset"], 9862)

    def test_multistream_requires_matching_substream_durations(self):
        # Two RFC 6716 zero-byte PLC frames, first with self-delimited size=0.
        head, tags, audio = self.bell[:3]
        payload = bytearray(head.body)
        payload[9] = 2
        payload[18] = 1
        payload.extend([2, 0, 0, 1])
        head = replace(head, laces=bytes([len(payload)]), body=bytes(payload))
        audio = replace(audio, flags=4, granule=960, laces=bytes([3]), body=bytes([0xf8, 0, 0xf8]))
        self.assertEqual(inspect([head, tags, audio])["playable_samples"], 648)
        with self.assertRaisesRegex(AuditError, "multistream packet"):
            inspect([head, tags, replace(audio, body=bytes([0xf8, 0, 0x80]))])
        payload[-1] = 2
        with self.assertRaisesRegex(AuditError, "channel map"):
            inspect([replace(head, body=bytes(payload)), tags, audio])
        payload[18] = 255
        with self.assertRaisesRegex(AuditError, "unsupported channel mapping"):
            inspect([replace(head, body=bytes(payload)), tags, audio])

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
