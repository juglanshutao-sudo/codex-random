import os
from pathlib import Path
import tempfile
import unittest

from debian_symbols import Snapshot
from unittest.mock import patch

from exports import publish


class ExportTests(unittest.TestCase):
    def test_destination_aliases_and_input_aliases(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            src = d / "first"
            src.write_text("original")
            symlink = d / "symlink"
            symlink.symlink_to(src)
            hard = d / "hard"
            os.link(src, hard)
            for path in (src, symlink, hard):
                with self.assertRaisesRegex(ValueError, "--json .*include"):
                    publish([("--json", path, "new")], [("include", src)])
                with self.assertRaisesRegex(ValueError, "--text .*--json"):
                    publish([("--json", src, "A"), ("--text", path, "B")], [])
                self.assertEqual(src.read_text(), "original")

    def test_failed_second_replace_restores_existing_or_absent_first_output(self):
        for existing in (True, False):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as folder:
                d = Path(folder)
                first, second = d/"json", d/"text"
                if existing:
                    first.write_text("prior JSON")
                second.write_text("prior text")
                replace = Path.replace

                def fail_second(path, destination):
                    if destination == second:
                        raise PermissionError("simulated late failure")
                    return replace(path, destination)

                with patch.object(Path, "replace", fail_second), self.assertRaises(PermissionError):
                    publish([("--json", first, "new JSON"), ("--text", second, "new text")], [])
                self.assertEqual(first.exists(), existing)
                if existing:
                    self.assertEqual(first.read_text(), "prior JSON")
                self.assertEqual(second.read_text(), "prior text")
                self.assertEqual(len(list(d.iterdir())), 1 + int(existing))

    def test_nested_include_alias_is_an_input(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            table, middle, inner = d/"lib.symbols", d/"middle", d/"inner"
            table.write_text('libexample.so.1 libexample1 #MINVER#\n#include "middle"\n')
            middle.write_text('#include "inner"\n')
            inner.write_text(' imported@Base 1\n')
            snap = Snapshot(table, "amd64")
            alias = d/"alias"
            alias.symlink_to(inner)
            with self.assertRaisesRegex(ValueError, "conflict"):
                publish([("--text", alias, "wrong")], [("left snapshot/include", p) for p in snap.files])
            self.assertEqual(inner.read_text(), ' imported@Base 1\n')
            self.assertTrue(alias.is_symlink())

    def test_backup_remains_accessible_when_os_refuses_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            first, second = d/"json", d/"text"
            first.write_text("original")
            replace = Path.replace

            def refuse(path, target):
                if target == second or path.name == "previous":
                    raise PermissionError("simulated")
                return replace(path, target)

            with patch.object(Path, "replace", refuse), self.assertRaisesRegex(OSError, "restore failed") as cm:
                publish([("--json", first, "replacement"), ("--text", second, "new text")], [])
            backup, = d.glob(".symbol-floor-*/previous")
            self.assertEqual(backup.read_text(), "original")
            self.assertIn(str(backup), str(cm.exception))

    def test_missing_referenced_file_cannot_be_used_as_output(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"absent"
            with self.assertRaisesRegex(ValueError, "conflict"):
                publish([("--json", p, "{}")], [("unresolved include", p)])
            self.assertFalse(p.exists())
