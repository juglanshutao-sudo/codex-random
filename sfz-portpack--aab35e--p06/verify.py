"""Verification entry point: python3 verify.py (stdlib only)."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
import zipfile

from sfzarchive import check, inventory, pack
from sfzdeps import PackError


PROJECT = Path(__file__).resolve().parent
ENTRY = "Keys/Studio.sfz"
REGIONS = "Keys/Layers/regions.sfz"
FELT = "Media/Felt/Warm Note.wav"
BRIGHT = "Media/Bright/Warm Note.wav"


class PortpackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "source library"
        shutil.copytree(PROJECT / "examples" / "library", self.root)
        self.output = self.base / "Delivered.zip"

    def cli(self, *args, success=True):
        proc = subprocess.run([sys.executable, str(PROJECT / "sfzpack.py"), *map(str, args)],
                              cwd=self.base, encoding='utf-8', capture_output=True,
                              env=dict(os.environ, PYTHONUTF8='1'))
        if success:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        else:
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)
        return proc

    def replace_zip(self, source, transform):
        changed = self.base / "Modified.zip"
        with zipfile.ZipFile(source) as before, zipfile.ZipFile(changed, "w") as after:
            for info in before.infolist():
                payload = transform(info.filename, before.read(info))
                if payload is not None:
                    after.writestr(info, payload)
        return changed

    def test_cli_scan_pack_move_and_reopen(self):
        wanted = {ENTRY, "Keys/Layers/dispatch.sfz", REGIONS, FELT, BRIGHT}
        original = {p.relative_to(self.root).as_posix(): p.read_bytes()
                    for p in self.root.rglob("*") if p.is_file()}
        manifest = json.loads(self.cli("scan", self.root, ENTRY).stdout)
        self.assertEqual({row["path"] for row in manifest["files"]}, wanted)
        for row in manifest["files"]:
            data = original[row["path"]]
            self.assertEqual(row["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(row["bytes"], len(data))
        refs = manifest["references"]
        self.assertEqual({r["target"] for r in refs if r["source"] == REGIONS and r["line"] == 2},
                         {FELT, BRIGHT})
        self.assertTrue(any(r["opcode"] == "builtin" and r["target"] == "*sine" for r in refs))
        with wave.open(str(self.root / FELT), "rb") as sample:
            self.assertEqual((sample.getnchannels(), sample.getframerate()), (1, 8000))
            self.assertGreater(sample.getnframes(), 0)
        self.cli("pack", self.root, ENTRY, self.output)
        self.assertEqual(original, {p.relative_to(self.root).as_posix(): p.read_bytes()
                                    for p in self.root.rglob("*") if p.is_file()})
        moved = self.base / "A different destination"
        moved.mkdir()
        delivery = self.output.rename(moved / "My instrument.zip")
        shutil.rmtree(self.root)
        self.cli("check", delivery)
        with zipfile.ZipFile(delivery) as archive:
            self.assertEqual(json.loads(archive.read("manifest.json")), manifest)
            self.assertEqual({s[8:] for s in archive.namelist() if s.startswith("library/") and not s.endswith("/")},
                             wanted)
            archive.extractall(moved)
        self.assertEqual(json.loads(self.cli("scan", moved / "library", ENTRY).stdout), manifest)

    def test_missing_case_and_cycle_source_locations(self):
        src = self.root / FELT
        data = src.read_bytes()
        src.unlink()
        error = self.cli("pack", self.root, ENTRY, self.output, success=False).stderr
        self.assertIn(f"{REGIONS}:2: missing", error)
        self.assertFalse(self.output.exists())
        src.with_name("warm note.wav").write_bytes(data)
        self.assertIn(f"{REGIONS}:2: case mismatch", self.cli("scan", self.root, ENTRY, success=False).stderr)
        src.with_name("warm note.wav").rename(src)
        (self.root / REGIONS).write_text('// nested cycle\n#include "Layers/dispatch.sfz"\n', encoding="utf8")
        self.assertIn(f"{REGIONS}:2: include cycle", self.cli("scan", self.root, ENTRY, success=False).stderr)

    def test_colliding_case_on_case_sensitive_volume(self):
        src = self.root / FELT
        second = src.with_name("WARM NOTE.WAV")
        if second.exists():
            self.skipTest("requires a case-sensitive volume")
        second.write_bytes(b"other")
        with self.assertRaisesRegex(PackError, r"regions.sfz:2: case collision"):
            inventory(self.root, ENTRY)

    def test_single_accented_spelling_is_preserved(self):
        for filename in ("Caf\u00e9.wav", "Cafe\u0301.wav"):
            with self.subTest(filename=ascii(filename)):
                self.output.unlink(missing_ok=True)
                sample = self.root / "Keys" / filename
                sample.write_bytes(b"accented recording")
                (self.root / ENTRY).write_text(f"<region> sample={filename}\n", encoding="utf8")
                built = pack(self.root, ENTRY, self.output)
                self.assertEqual(check(self.output), built)
                with zipfile.ZipFile(self.output) as archive:
                    self.assertEqual(archive.read("library/Keys/" + filename), b"accented recording")
                sample.unlink()

    def test_equivalent_file_and_directory_names_locate_both_references(self):
        for directory in (False, True):
            with self.subTest(directory=directory):
                base = self.root / "Keys"
                names = ["Caf\u00e9", "Cafe\u0301"]
                values = [name + ("/take.wav" if directory else ".wav") for name in names]
                for index, path in enumerate(values):
                    dest = base / path
                    if directory:
                        if dest.parent.exists() and index:
                            self.skipTest("volume aliases canonically equivalent directory names")
                        dest.parent.mkdir(exist_ok=True)
                    if dest.exists() and index:
                        self.skipTest("volume aliases canonically equivalent filenames")
                    dest.write_bytes(bytes([index]))
                (self.root / ENTRY).write_text("".join(f"<region> sample={s}\n" for s in values), encoding="utf8")
                with self.assertRaisesRegex(PackError, "Unicode normalization collision") as failure:
                    pack(self.root, ENTRY, self.output)
                message = str(failure.exception)
                for index, name in enumerate(names, 1):
                    self.assertIn(name, message)
                    self.assertIn(ENTRY + ":" + str(index), message)
                self.assertFalse(self.output.exists())

    def test_archive_equivalent_directory_prefixes_show_both_sources(self):
        pack(self.root, ENTRY, self.output)
        values = ["Caf\u00e9/low.wav", "Cafe\u0301/high.wav"]
        def add_refs(name, data):
            if name == "manifest.json":
                manifest = json.loads(data)
                for i, value in enumerate(values, 1):
                    manifest["references"].append({"source": "split.sfz", "line": i, "opcode": "sample", "target": value})
                return json.dumps(manifest).encode()
            return data
        changed = self.replace_zip(self.output, add_refs)
        with zipfile.ZipFile(changed, "a") as archive:
            for value in values:
                archive.writestr("library/" + value, b"sample")
        with self.assertRaisesRegex(PackError, "Unicode normalization collision") as failure:
            check(changed)
        self.assertIn("split.sfz:1", str(failure.exception))
        self.assertIn("split.sfz:2", str(failure.exception))

    def test_path_escape_macro_and_unknown_directive(self):
        text_cases = [
            ('#include "../../escape.sfz"', "leaves library root"),
            ('<region> sample=C:\\Drums\\x.wav', "literal relative path"),
            ("<control> default_path=../../", "leaves library root"),
            ("<region> sample=$HERE/take.wav", "macros"),
            ("#define PATH foo", "preprocessor directive"),
            ("<region> sample=*mystery", "unknown built-in"),
        ]
        for instruction, message in text_cases:
            with self.subTest(instruction=instruction):
                (self.root / REGIONS).write_text("// line 1\n" + instruction, encoding="utf-8")
                error = self.cli("scan", self.root, ENTRY, success=False).stderr
                self.assertIn(f"{REGIONS}:2:", error)
                self.assertIn(message, error)

    def test_inline_state_reset_comments_quoted_names_and_directories(self):
        home = self.root / "Keys"
        (home / "navigate").mkdir()
        (home / "empty").mkdir()
        filename = "Local key=60.wav"
        (home / filename).write_bytes(b"fixture")
        (home / "Studio.sfz").write_text(
            '<control> default_path=empty\n'
            '#include "Layers/dispatch.sfz"\n'
            '<region> sample="Local key=60.wav" key=64 // sample=missing.wav\n',
            encoding="utf-8-sig",
        )
        (self.root / REGIONS).write_text(
            '/* ignored\nsample=bad.wav */ <control> default_path=\n'
            '<region> sample="navigate\\..\\Local key=60.wav" key=63\n', encoding="utf-8"
        )
        built = pack(self.root, ENTRY, self.output)
        self.assertEqual(check(self.output), built)
        self.assertIn("Keys/empty", built["directories"])
        self.assertIn("Keys/navigate", built["directories"])
        self.assertEqual({r["path"] for r in built["files"] if "sample" in r["roles"]}, {"Keys/" + filename})

    def test_recipient_locates_and_recovers_one_missing_layer(self):
        pack(self.root, ENTRY, self.output)
        shutil.rmtree(self.root)
        destination = self.base / "Moved library"
        self.assertIn("Studio.sfz", self.cli("unpack", self.output, destination).stdout)
        expected = inventory(destination, ENTRY)
        hits = json.loads(self.cli("locate", self.output, "Warm Note.wav").stdout)
        self.assertEqual({row["path"] for row in hits}, {FELT, BRIGHT})
        self.assertTrue(all(row["references"] == [REGIONS + ":2", REGIONS + ":3"] for row in hits))
        (destination / FELT).unlink()
        self.assertIn("exact relative path", self.cli("restore", self.output, destination, "Warm Note.wav", success=False).stderr)
        self.cli("restore", self.output, destination, FELT)
        self.assertEqual(expected, inventory(destination, ENTRY))
        self.assertIn("already exists", self.cli("restore", self.output, destination, FELT, success=False).stderr)
        (destination / FELT).unlink()
        (destination / ENTRY).write_text("// new mix", encoding="utf8")
        self.assertIn("mapping differs", self.cli("restore", self.output, destination, FELT, success=False).stderr)
        self.assertFalse((destination / FELT).exists())

    def test_failed_delivery_cleans_only_new_directory(self):
        pack(self.root, ENTRY, self.output)
        bad = self.replace_zip(self.output, lambda name, data: None if name == "library/" + FELT else data)
        destination = self.base / "Delivery"
        self.cli("unpack", bad, destination, success=False)
        self.assertFalse(destination.exists())
        destination.mkdir()
        unrelated = destination / "keep.txt"
        unrelated.write_bytes(b"keep")
        self.cli("unpack", self.output, destination, success=False)
        self.assertEqual(unrelated.read_bytes(), b"keep")

    def test_deterministic_and_existing_destinations(self):
        pack(self.root, ENTRY, self.output)
        second = self.base / "again.zip"
        pack(self.root, ENTRY, second)
        self.assertEqual(self.output.read_bytes(), second.read_bytes())
        sample = self.root / FELT
        before = sample.read_bytes()
        self.assertIn("already exists", self.cli("pack", self.root, ENTRY, sample, success=False).stderr)
        self.assertEqual(sample.read_bytes(), before)

    def test_rejects_corrupt_content_and_missing_member(self):
        pack(self.root, ENTRY, self.output)
        def tamper(name, payload):
            if name == "library/" + FELT:
                return payload[:-1] + bytes([payload[-1] ^ 1])
            return payload
        modified = self.replace_zip(self.output, tamper)
        self.assertIn(FELT, self.cli("check", modified, success=False).stderr)
        modified = self.replace_zip(self.output, lambda name, data: None if name == "library/" + FELT else data)
        self.assertIn(f"{REGIONS}:2: missing", self.cli("check", modified, success=False).stderr)

    def test_rejects_extra_and_unsafe_members(self):
        pack(self.root, ENTRY, self.output)
        for name, message in [("library/drop.wav", "dependency closure"),
                              ("library/../outside.wav", "invalid ZIP path"),
                              ("library/media/drop.wav", "case collision")]:
            with self.subTest(name=name):
                changed = self.base / "extra.zip"
                shutil.copyfile(self.output, changed)
                with zipfile.ZipFile(changed, "a") as archive:
                    archive.writestr(name, b"extra")
                self.assertIn(message, self.cli("check", changed, success=False).stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
