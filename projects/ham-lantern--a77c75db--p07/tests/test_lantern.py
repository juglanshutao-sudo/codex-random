import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

import ham_lantern as ham

BASE = Path(__file__).resolve().parents[1]
TINY = BASE/"evidence"/"raw.iff"


def chunk(tag, body):
    return tag + struct.pack(">I", len(body))+body+bytes(len(body)%2)


def sample(body, *, width=1, height=1, comp=1, mask=0, cmap=None, mode=0x800, depth=6, extra=b""):
    bm = struct.pack(">HHhhBBBBHBBhh",width,height,0,0,depth,mask,comp,0,0,1,1,width,height)
    palette = cmap if cmap is not None else bytes.fromhex("123456 657483") + bytes(42)
    return chunk(b"FORM",b"ILBM"+chunk(b"BMHD",bm)+chunk(b"CAMG",struct.pack(">I",mode))+
                 chunk(b"CMAP",palette)+extra+chunk(b"BODY",body))


def cli(*args):
    return subprocess.run([sys.executable, str(BASE/"ham_lantern.py"), *map(str,args)],
                          capture_output=True, text=True)


class LanternTests(unittest.TestCase):
    def test_all_pixel_values_modes_and_boundaries(self):
        expected = ["445566","4455aa","bb55aa","bbccaa","1122ff","11eeff","ddeeff","112233"]
        for path in [TINY, BASE/"evidence"/"byterun.iff"]:
            raw = path.read_bytes()
            image = ham.Image(raw)
            for i, rgb in enumerate(expected):
                p = image.decode((i%4,i//4))["pixel"]
                self.assertEqual(bytes(p["rgba"][:3]).hex(),rgb)
                code = sum(((raw[q["data_offset"]] >> q["bit"])&1) << q["plane"] for q in p["plane_bits"])
                self.assertEqual(code, p["code"])
            self.assertEqual(image.decode()["operations"],dict(palette=2,blue=2,red=2,green=2))

    def test_per_channel_provenance_and_reset(self):
        im = ham.Image(TINY.read_bytes())
        s = im.decode((3,0))["pixel"]["sources"]
        self.assertEqual([s[c]["x"] for c in "RGB"],[2,3,1])
        s = im.decode((0,1))["pixel"]["sources"]
        self.assertEqual([s[c]["kind"] for c in "RGB"],["row-start","row-start","blue"])
        self.assertEqual(im.data[s["G"]["cmap_offset"]],0x22)
        s = im.decode((0,0))["pixel"]["sources"]["B"]
        self.assertEqual((s["register"],im.data[s["cmap_offset"]]),(1,0x66))

    def test_mutation_replay_matches_writer_span(self):
        # Flip one B nibble bit at x=1. Only B changes until next row.
        before = ham.Image(TINY.read_bytes())
        point = before.decode((1,0))["pixel"]
        self.assertEqual(point["holds_through"],dict(R=1,G=2,B=3))
        bit = point["plane_bits"][0]
        altered = bytearray(before.data)
        altered[bit["data_offset"]] ^= 1 << bit["bit"]
        after = ham.Image(bytes(altered))
        changed = []
        for y in range(2):
            for x in range(4):
                a = before.decode((x,y))["pixel"]["rgba"]
                b = after.decode((x,y))["pixel"]["rgba"]
                changed.extend((x,y,c) for c in range(4) if a[c] != b[c])
        self.assertEqual(changed,[(1,0,2),(2,0,2),(3,0,2)])
        # A palette reload with identical RGB still ends all former writers.
        two = ham.Image(sample(bytes(12),width=2,comp=0))
        self.assertEqual(two.decode((0,0))["pixel"]["holds_through"], dict.fromkeys("RGB",0))

    def test_explicit_mask_invisible_writer_still_mutates_color(self):
        # pixel 0 sets base 1, hidden. Pixel 1 sets blue 15, opaque.
        words = [b"\xc0\x00"] + [b"\x40\x00"]*4 + [b"\x00\x00",b"\x40\x00"]
        im = ham.Image(sample(b"".join(words),width=2,comp=0,mask=1))
        a = im.decode((0,0))["pixel"]
        b = im.decode((1,0))["pixel"]
        self.assertEqual(a["rgba"],[0x65,0x74,0x83,0])
        self.assertEqual(b["rgba"],[0x65,0x74,255,255])
        self.assertEqual(b["sources"]["R"]["x"],0)
        self.assertEqual(len(b["plane_bits"]),7)
        self.assertEqual(im.decode()["transparent_pixels"],1)

    def test_max_runs_literal_and_repeat(self):
        literal = bytes([127])+bytes(128)
        repeat = bytes([129,0])
        im = ham.Image(sample((literal+repeat)*3,width=1024))
        self.assertEqual(im.decode()["operations"]["palette"],1024)

    def test_reject_crossing_even_if_full_body_length_matches(self):
        with self.assertRaisesRegex(ham.FormatError,"row 0 plane 0.*crosses"):
            ham.Image(sample(bytes([245,0]))).decode()

    def test_truncation_noop_and_trailer(self):
        for body, msg in [(b"\x80","missing"),(b"\x01\x00","truncated"),(b"\xff","truncated"),
                          (b"\xff\x00"*6+b"\x01","unconsumed")]:
            with self.subTest(body=body), self.assertRaisesRegex(ham.FormatError,msg):
                ham.Image(sample(body)).decode()
        self.assertEqual(ham.Image(sample(b"\xff\x00"*6+b"\x80")).decode()["width"],1)

    def test_palette_policy_mask_modes_and_unavailable_register(self):
        self.assertEqual(ham.Image(sample(bytes(12),comp=0),"ocs").decode((0,0))["pixel"]["rgba"][:3],
                         [0x11,0x33,0x55])
        with self.assertRaisesRegex(ham.FormatError,"absent CMAP"):
            ham.Image(sample(b"\x80\0"+bytes(10),comp=0,cmap=bytes(3))).decode()
        for kw in [dict(depth=8),dict(mode=0),dict(mode=0x880),dict(mask=3),dict(comp=2)]:
            with self.subTest(kw=kw), self.assertRaises(ham.FormatError):
                ham.Image(sample(bytes(12),**kw))

    def test_active_color_cycle_is_outside_static_profile(self):
        def source(flags):
            cycle = struct.pack(">HHHBB", 0, 8192, flags, 0, 1)
            return sample(bytes(12), comp=0, extra=chunk(b"CRNG", cycle))
        self.assertIsInstance(ham.Image(source(0)), ham.Image)
        with self.assertRaisesRegex(ham.FormatError, "CRNG"):
            ham.Image(source(1))

    def test_chunks_padding_duplicates_limits_and_dynamic_palette(self):
        im = ham.Image(sample(bytes(12),comp=0,extra=chunk(b"ANNO",b"x")))
        self.assertEqual(im.decode()["width"],1)
        for invalid in [sample(bytes(12),width=5000,height=5000),sample(bytes(12),extra=chunk(b"CAMG",bytes(4))),
                        sample(bytes(12),extra=chunk(b"PCHG",b"")), sample(bytes(12),width=0),
                        chunk(b"FORM", b"ILBM"+b"ANNO\0\0\0\x09x")]:
            with self.subTest(size=len(invalid)), self.assertRaises(ham.FormatError):
                ham.Image(invalid)

    def test_17_pixel_stride_and_distinct_row_writers(self):
        raw = (bytes.fromhex("000080ff") + bytes(4)*5) * 2
        im = ham.Image(sample(raw,width=17,height=2,comp=0))
        self.assertEqual(im.row_bytes,4)
        p = im.decode((16,1))["pixel"]
        self.assertEqual(p["code"],1)
        self.assertEqual(p["sources"]["R"]["y"],1)

    def test_cli_export_atomic_png_and_trace(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"dest.png"
            self.assertEqual(cli("export",TINY,out).returncode,0)
            raw = out.read_bytes()
            self.assertTrue(raw.startswith(b"\x89PNG"))
            p = 8
            idat = b""
            while p < len(raw):
                size, tag = struct.unpack_from(">I4s",raw,p)
                data = raw[p+8:p+8+size]
                self.assertEqual(zlib.crc32(tag+data),int.from_bytes(raw[p+8+size:p+12+size],"big"))
                if tag == b"IDAT":
                    idat += data
                p += size+12
            self.assertEqual(zlib.decompress(idat)[:5],bytes.fromhex("00 44 55 66 ff"))
            bad = Path(tmp)/"bad.iff"
            bad.write_bytes(sample(b"\xff\x00"*5))
            self.assertEqual(cli("export",bad,out).returncode,2)
            self.assertEqual(out.read_bytes(),raw)
            self.assertEqual(cli("export",bad,bad).returncode,2)
            self.assertEqual(cli("trace",TINY,-1,1).returncode,2)
            self.assertEqual(json.loads(cli("trace",TINY,0,1).stdout)["rgba"],[17,34,255,255])
            self.assertEqual(json.loads(cli("inspect",TINY).stdout)["height"],2)

    def test_short_raw_and_late_body_failure_in_trace(self):
        with self.assertRaisesRegex(ham.FormatError,"row 1 plane 5"):
            ham.Image(sample(bytes(22),height=2,comp=0)).decode((0,0))


if __name__ == "__main__":
    unittest.main()
