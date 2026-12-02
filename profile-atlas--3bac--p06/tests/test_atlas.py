import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess
import sys
import unittest

from profile_atlas import decode, inspect

ROOT = Path(__file__).resolve().parents[1]
CLEAN = (ROOT / "examples/srgb.icc").read_bytes()
BAD = (ROOT / "examples/misaddressed.icc").read_bytes()


def codes(report):
    return {d["code"] for d in report["diagnostics"]}


def u32write(data, offset, value):
    copy = bytearray(data)
    struct.pack_into(">I", copy, offset, value)
    return bytes(copy)


def directory(entries, file_len):
    data = bytearray(file_len)
    data[:128] = CLEAN[:128]
    data[84:100] = bytes(16)
    struct.pack_into(">I", data, 0, file_len)
    struct.pack_into(">I", data, 128, len(entries))
    for i, (name, start, length) in enumerate(entries):
        struct.pack_into(">4sII", data, 132 + i * 12, name, start, length)
        if start + 8 <= len(data):
            data[start:start+4] = b"data"
    return bytes(data)


class AtlasTest(unittest.TestCase):
    def test_real_three_aliases(self):
        r = inspect(CLEAN)
        self.assertFalse(r["diagnostics"])
        b, = [b for b in r["blocks"] if len(b["members"]) > 1]
        self.assertEqual([r["tags"][i]["signature"] for i in b["members"]], ["rTRC", "gTRC", "bTRC"])
        self.assertEqual(b["value"]["function"], 3)
        self.assertAlmostEqual(b["value"]["parameters"][0], 2.4, places=4)
        xyz = next(b for b in r["blocks"] if r["tags"][b["members"][0]]["signature"] == "wtpt")
        self.assertEqual(xyz["value"]["first_xyz"][1], 1)

    def test_malformed_demo(self):
        r = inspect(BAD)
        self.assertEqual(codes(r), {"layout_gap", "beyond_file", "beyond_profile", "overlap"})
        hit, = [d for d in r["diagnostics"] if d["code"] == "overlap"]
        self.assertEqual(hit["intersection"], [464, 480])
        self.assertTrue(all(r["blocks"][i]["value"] is None for i in hit["blocks"]))

    def test_short_headers_and_untrusted_count(self):
        for size in (0, 1, 36, 127, 128, 131):
            self.assertEqual(codes(inspect(CLEAN[:size])), {"short_header"})
        self.assertEqual(codes(inspect(u32write(CLEAN, 128, 0xffffffff))), {"truncated_table"})

    def test_same_start_different_size_and_adjacent(self):
        r = inspect(directory([(b"one1", 168, 20), (b"two2", 168, 12), (b"tri3", 188, 12)], 200))
        self.assertEqual(len(r["blocks"]), 3)
        self.assertIn("overlap", codes(r))
        self.assertEqual(sum(d["code"] == "overlap" for d in r["diagnostics"]), 1)

    def test_directory_and_integer_bounds(self):
        r = inspect(u32write(CLEAN, 136, 0xfffffffc))
        self.assertIn("beyond_file", codes(r))
        self.assertIsNone(r["tags"][0]["block"])
        self.assertGreater(r["tags"][0]["end"], 2**32)
        self.assertIn("directory_intrusion", codes(inspect(u32write(CLEAN, 136, 128))))
        self.assertIn("unaligned", codes(inspect(u32write(CLEAN, 136, 265))))
        self.assertIn("short_payload", codes(inspect(u32write(CLEAN, 140, 0))))

    def test_separate_declared_and_physical_boundary(self):
        self.assertIn("beyond_file", codes(inspect(CLEAN[:-2])))
        a = inspect(u32write(CLEAN, 0, len(CLEAN)-1))
        self.assertIn("beyond_profile", codes(a))
        self.assertNotIn("beyond_file", codes(a))

    def test_padding_and_gaps(self):
        a = bytearray(CLEAN)
        a[318] = 16
        self.assertEqual(codes(inspect(a)), {"nonzero_padding"})
        self.assertIn("missing_padding", codes(inspect(directory([(b"test", 144, 9)], 153))))
        self.assertIn("layout_gap", codes(inspect(directory([(b"test", 148, 8)], 160))))

    def test_duplicate_names_and_incompatible_alias(self):
        a = bytearray(CLEAN)
        a[132:136] = b"wtpt"
        self.assertIn("duplicate_signature", codes(inspect(a)))
        a[132+7*12:136+7*12] = b"lumi"
        self.assertIn("tag_type_mismatch", codes(inspect(a)))

    def test_v4_digest_masks_header(self):
        a = bytearray(CLEAN)
        a[44:48] = b"abcd"
        a[64:68] = b"efgh"
        reference = a.copy()
        reference[44:48] = reference[64:68] = bytes(4)
        reference[84:100] = bytes(16)
        a[84:100] = hashlib.md5(reference).digest()
        self.assertEqual(inspect(a)["header"]["profile_id"]["status"], "match")
        a[40] ^= 1
        self.assertIn("profile_id_mismatch", codes(inspect(a)))

    def test_all_locales_checked_and_stride_used(self):
        text = "墨".encode("utf-16-be")
        tag = b"mluc" + bytes(4) + struct.pack(">II",2,16)
        for lang in (b"zhCN", b"zhTW"):
            tag += struct.pack(">4sIII", lang, len(text), 48, 0)
        value = decode(tag + text, "mluc")
        self.assertEqual([p["text"] for p in value["previews"]], ["墨","墨"])
        with self.assertRaisesRegex(ValueError, "string 1"):
            decode(u32write(tag + text, 40, 40), "mluc")

    def test_curves_and_unknown_type(self):
        self.assertEqual(decode(bytes(12), "curv"), {"curve":"identity"})
        self.assertEqual(decode(bytes(8)+struct.pack(">IH",1,512), "curv")["gamma"],2)
        with self.assertRaises(ValueError):
            decode(bytes(8)+struct.pack(">I",0xffffffff),"curv")
        self.assertIsNone(decode(bytes(12), "what"))

    def test_overlap_witnesses_cover_all_conflicted_ranges(self):
        rng = random.Random(228)
        for _ in range(80):
            spans = [(rng.randrange(140,170)*4, rng.randrange(2,10)*4) for _ in range(20)]
            entries = [(f"{i:04}".encode(), o, n) for i,(o,n) in enumerate(spans)]
            r = inspect(directory(entries, 760))
            blocks = r["blocks"]
            expected = {a["id"] for a in blocks for b in blocks if a != b and
                        max(a["start"], b["start"]) < min(a["end"], b["end"])}
            witnessed = {i for d in r["diagnostics"] if d["code"] == "overlap" for i in d["blocks"]}
            self.assertEqual(witnessed, expected)

    def test_cli_reports_reopen(self):
        for filename, status in (("srgb.icc",0), ("misaddressed.icc",1), ("missing.icc",2)):
            result = subprocess.run([sys.executable, str(ROOT / "profile_atlas.py"), "--json",
                                     str(ROOT / "examples" / filename)], capture_output=True)
            self.assertEqual(result.returncode, status)
            if status != 2:
                parsed = json.loads(result.stdout)
                self.assertEqual(parsed["format"], 1)
                self.assertEqual(parsed, inspect((ROOT/"examples"/filename).read_bytes()))
            else:
                self.assertTrue(result.stderr)


if __name__ == "__main__":
    unittest.main()
