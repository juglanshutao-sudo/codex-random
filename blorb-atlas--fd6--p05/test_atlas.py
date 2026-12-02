"""Acceptance tests use literal positions from the hand probe and the release."""
import contextlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from atlas import Atlas
from evidence.v0_probe import run
from examples.build import package


ROOT = Path(__file__).parent
CLEAN = ROOT / "examples/tide-bell.zblorb"
BROKEN = ROOT / "examples/misbound.zblorb"


def inspect(blob):
    return Atlas(io.BytesIO(blob))


def replace(blob, pos, data):
    return blob[:pos] + data + blob[pos + len(data):]


def word(blob, pos, n):
    return replace(blob, pos, struct.pack(">I", n))


def codes(atlas):
    return [i["code"] for i in atlas.issues]


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "atlas.py"), *map(str, args)],
                          capture_output=True, text=True, timeout=10)


class TestAtlas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with contextlib.redirect_stdout(io.StringIO()):
            cls.tiny = run()

    def test_hand_layout_and_alias(self):
        a = inspect(self.tiny)
        self.assertEqual(a.issues, [])
        self.assertEqual(a.aliases, [dict(target=94, keys=[("Pict", 3), ("Pict", 9)])])
        self.assertEqual(a.cover["target"], 110)
        self.assertEqual(a.keys["Exec", 0][0]["chunk"]["payload_start"], 90)

    def test_wrong_bytes_identify_regions_and_field(self):
        for offset, expected in [(0, "form_header"), (73, "chunk_header"), (80, "payload"),
                                 (81, "padding"), (len(self.tiny), "outside_file"),
                                 (0xffffffff, "outside_file")]:
            with self.subTest(offset=offset):
                a = inspect(word(self.tiny, 44, offset))
                row = a.report(("Pict", 3))["lookup"]["rows"][0]
                self.assertEqual(row["region"], expected)
                self.assertEqual((a.issues[0]["code"], a.issues[0]["offset"]), ("bad_target", 44))

    def test_trailing_and_truncated_form(self):
        a = inspect(word(self.tiny + b"more", 44, len(self.tiny)))
        self.assertEqual(a.resources[1]["region"], "outside_form")
        self.assertIn("form_size", codes(a))
        a = inspect(word(self.tiny, 76, 0xffffffff))
        self.assertIn("chunk_overrun", codes(a))
        self.assertEqual(a.resources[1]["region"], "unparsed")
        self.assertIn("form_size", codes(inspect(self.tiny[:-1])))

    def test_duplicates_and_missing_cover(self):
        a = inspect(word(self.tiny, 52, 3))
        self.assertEqual(a.report(("Pict", 3))["lookup"]["status"], "ambiguous")
        self.assertIn("duplicate_key", codes(a))
        a = inspect(word(self.tiny, len(self.tiny) - 4, 404))
        self.assertIn("cover_target", codes(a))
        self.assertIn("cover_rectangle", codes(inspect(word(self.tiny, len(self.tiny) - 4, 9))))

    def test_recognized_and_extension_types(self):
        a = inspect(word(self.tiny, 44, 72))
        self.assertIn("wrong_type", codes(a))
        self.assertEqual(a.resources[1]["status"], "invalid")
        a = inspect(replace(self.tiny, 94, b"NEW "))
        self.assertEqual(a.resources[1]["status"], "unknown")
        self.assertTrue(all(i["severity"] == "warning" for i in a.issues))

    def test_invalid_indices_cannot_authorize_lookup(self):
        for source, fault in [(word(self.tiny, 20, 0xffffffff), "index_length"),
                              (replace(self.tiny, 12, b"JUNK"), "index_count"),
                              (replace(self.tiny, 94, b"RIdx"), "index_count"),
                              (replace(replace(self.tiny, 12, b"JUNK"), 94, b"RIdx"), "index_position")]:
            a = inspect(source)
            self.assertIn(fault, codes(a))
            self.assertEqual(a.report(("Pict", 3))["lookup"]["status"], "unavailable")

    def test_cover_and_outer_boundaries(self):
        self.assertIn("nonzero_pad", codes(inspect(replace(self.tiny, 81, b"X"))))
        altered = replace(self.tiny, 94, b"Fspc")[:-12]
        self.assertIn("cover_size", codes(inspect(word(altered, 4, len(altered) - 8))))
        self.assertIn("duplicate_cover", codes(inspect(replace(self.tiny, 94, b"Fspc"))))
        self.assertIn("short_form", codes(inspect(b"FORM")))
        self.assertIn("not_blorb", codes(inspect(replace(self.tiny, 8, b"AIFF"))))
        self.assertIn("form_too_short", codes(inspect(word(self.tiny, 4, 2))))

    def test_audio_subtype_and_physical_order(self):
        data = CLEAN.read_bytes()
        a = inspect(data)
        self.assertEqual(a.keys["Snd ", 3][0]["chunk"]["subtype"], "AIFF")
        self.assertIn("wrong_type", codes(inspect(replace(data, 1560, b"ILBM"))))
        rows = data[24:96]
        # A different logical order keeps identical physical bytes.
        a = inspect(replace(data, 24, rows[-12:] + rows[:-12]))
        self.assertEqual(a.issues, [])
        self.assertEqual(a.keys["Snd ", 3][0]["target"], 1552)

    def test_executable_entrypoint_and_sidecar(self):
        with tempfile.TemporaryDirectory() as location:
            path = Path(location) / "renumbered.zblorb"
            path.write_bytes(word(CLEAN.read_bytes(), 28, 1))
            for options in [[], ["--lookup", "Exec", "1"], ["--lookup", "Exec", "0"]]:
                result = cli(path, *options, "--json")
                self.assertEqual(result.returncode, 1)
                report = json.loads(result.stdout)
                self.assertIn(("missing_exec_zero", 28),
                              [(d["code"], d["offset"]) for d in report["issues"]])
            # Empty RIdx in a resources-only sidecar is legal.
            path.write_bytes(bytes.fromhex("46 4f 52 4d 00000010 49465253 52496478 00000004 00000000"))
            self.assertEqual(cli(path).returncode, 0)
        # A secondary version retains its own physical lookup and a portability warning.
        extra = replace(word(self.tiny, 44, 82), 36, b"Exec")
        a = inspect(extra)
        self.assertEqual([i["severity"] for i in a.issues], ["warning"])
        self.assertEqual(a.report(("Exec", 3))["lookup"]["status"], "resolved")

    def test_vignette_reproducible_and_cli(self):
        self.assertEqual(package(), (CLEAN.read_bytes(), BROKEN.read_bytes()))
        p = cli(CLEAN, "--lookup", "Snd", 3, "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["lookup"]["rows"][0]["target"], 1552)
        p = cli(BROKEN, "--lookup", "Snd", 3, "--json")
        self.assertEqual(p.returncode, 1)
        r = json.loads(p.stdout)
        self.assertEqual(r["lookup"]["rows"][0]["region"], "payload")
        self.assertEqual(r["issues"][0]["offset"], 80)
        self.assertEqual(cli(CLEAN, "--lookup", "Pict", 101).returncode, 3)
        self.assertEqual(cli(CLEAN, "--lookup", "Pict", -1).returncode, 2)
        self.assertEqual(cli(CLEAN.parent / "missing-file").returncode, 2)
        self.assertIn("Shared header @1290", cli(CLEAN).stdout)

    def test_every_prefix_is_diagnosed(self):
        for n in range(len(self.tiny)):
            a = inspect(self.tiny[:n])
            self.assertTrue(a.issues, n)
            self.assertIn("lookup", a.report(("Pict", 7)))


if __name__ == "__main__":
    unittest.main()
