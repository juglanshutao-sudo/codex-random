"""Public export workflow, concurrent publication and write-error regression tests."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import atlas
from test_atlas import CLEAN, BROKEN, cli, replace


class TestExport(unittest.TestCase):
    def test_native_resource_files(self):
        raw = CLEAN.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cases = [("Snd", 3, 1552, 7206), ("Pict", 7, 1314, 1552),
                     ("Exec", 0, 122, 1290), ("Data", 1, 7214, 7245),
                     ("Pict", 3, 1298, 1306), ("Pict", 9, 1298, 1306)]
            for i, (usage, number, start, end) in enumerate(cases):
                target = root / str(i)
                result = cli(CLEAN, "--lookup", usage, number, "--export", target, "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                info = json.loads(result.stdout)["export"]
                self.assertEqual((info["start"], info["end"], info["bytes"]), (start, end, end - start))
                self.assertEqual(target.read_bytes(), raw[start:end])
                self.assertEqual(info["sha256"], hashlib.sha256(raw[start:end]).hexdigest())
            self.assertTrue((root / "0").read_bytes().startswith(b"FORM"))
            self.assertTrue((root / "1").read_bytes().startswith(b"\x89PNG"))
        self.assertEqual(CLEAN.read_bytes(), raw)

    def test_validation_and_existing_destinations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target, source = root / "take", root / "release.blb"
            source.write_bytes(CLEAN.read_bytes())
            target.symlink_to(source)
            for existing in (target, source):
                self.assertEqual(cli(source, "--lookup", "Snd", 3, "--export", existing).returncode, 2)
            self.assertTrue(target.is_symlink())
            self.assertEqual(source.read_bytes(), CLEAN.read_bytes())
            target.unlink()
            for package, key, number, expected in [(BROKEN,"Pict",7,1), (CLEAN,"Pict",999,3)]:
                r = cli(package, "--lookup", key, number, "--export", target, "--json")
                self.assertEqual(r.returncode, expected)
                self.assertEqual(json.loads(r.stdout)["export"]["status"], "withheld")
                self.assertFalse(target.exists())
            source.write_bytes(replace(CLEAN.read_bytes(), 1306, b"NEW "))
            r = cli(source, "--lookup", "Pict", 7, "--export", target, "--json")
            self.assertEqual(r.returncode, 3)
            self.assertFalse(target.exists())
            self.assertEqual(cli(CLEAN, "--export", target).returncode, 2)

    def test_only_one_concurrent_publisher(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "single.aiff"
            def publish(_):
                return cli(CLEAN, "--lookup", "Snd", 3, "--export", target).returncode
            with ThreadPoolExecutor(max_workers=4) as workers:
                self.assertEqual(sorted(workers.map(publish, range(4))), [0, 2, 2, 2])
            self.assertEqual(target.read_bytes(), CLEAN.read_bytes()[1552:7206])
            self.assertEqual(list(Path(folder).iterdir()), [target])

    def test_large_odd_payload_and_source_change(self):
        payload = bytes(range(256)) * 9000 + b"end"
        index = struct.pack(">4sII4sII", b"RIdx", 16, 1, b"Data", 8, 36)
        body = b"IFRS" + index + struct.pack(">4sI", b"BINA", len(payload)) + payload + bytes(1)
        with tempfile.TemporaryDirectory() as directory:
            owner = Path(directory)
            source, target = owner / "catalog.blb", owner / "data.bin"
            source.write_bytes(b"FORM" + struct.pack(">I", len(body)) + body)
            args = [str(source), "--lookup", "Data", "8", "--export", str(target)]
            self.assertEqual(cli(*args).returncode, 0)
            self.assertEqual(target.read_bytes(), payload)
            target.unlink()
            def touch_source(_fd):
                with source.open("ab") as writer:
                    writer.write(b"x")
            with patch("atlas.os.fsync", side_effect=touch_source), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as cm:
                    atlas.main(args)
            self.assertEqual(cm.exception.code, 2)
            self.assertEqual(list(owner.iterdir()), [source])

    def test_failed_publication_cleans_partial_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "take.aiff"
            before = CLEAN.read_bytes()
            error = io.StringIO()
            with patch("atlas.os.fsync", side_effect=OSError("simulated full output device")), contextlib.redirect_stderr(error):
                with self.assertRaises(SystemExit) as cm:
                    atlas.main([str(CLEAN), "--lookup", "Snd", "3", "--export", str(target)])
            self.assertEqual(cm.exception.code, 2)
            self.assertEqual(list(Path(folder).iterdir()), [])
            self.assertIn("simulated full output device", error.getvalue())
            self.assertEqual(before, CLEAN.read_bytes())
