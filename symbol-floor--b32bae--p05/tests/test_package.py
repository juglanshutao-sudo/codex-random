import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.root = self.folder/"stage"
        self.root.mkdir()
        self.manifest = self.folder/"manifest.json"

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT/"floor.py"), *args],
                              capture_output=True, text=True)

    def compile(self, name):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        subprocess.run(["cc", "-fPIC", "-shared", "-nostdlib", str(ROOT/"fixtures/zlib/consumer.c"),
                        "-o", str(path), "-lz"], check=True)
        return path

    def test_deterministic_tree_preserves_same_basename_skips_non_dynamic(self):
        elf = self.compile("plugins/b/app.so")
        self.compile("plugins/a/app.so")
        (self.root/"file").write_bytes(b"data")
        (self.root/"alias").symlink_to(elf)
        (self.root/"external").symlink_to(self.folder, target_is_directory=True)
        subprocess.run(["cc", "-c", str(ROOT/"fixtures/zlib/consumer.c"), "-o", self.root/"one.o"], check=True)
        os.mkfifo(self.root/"pipe")
        a = self.cli("extract-package", self.root, "-o", self.manifest)
        self.assertEqual(a.returncode, 0, a.stderr)
        self.assertIn("2 dynamic ELF objects", a.stderr)
        text = self.manifest.read_text()
        self.assertEqual([r["binary"] for r in json.loads(text)],["plugins/a/app.so","plugins/b/app.so"])
        self.assertEqual(self.cli("extract-package", self.root).stdout, text)

    def test_bad_elf_no_elf_and_nested_output_preserve_existing_files(self):
        self.manifest.write_text("previous")
        result = self.cli("extract-package", self.root, "-o", self.manifest)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no ELF", result.stderr)
        item = self.compile("first.so")
        (self.root/"truncated").write_bytes(b"\x7fELF")
        result = self.cli("extract-package", self.root, "-o", self.manifest)
        self.assertEqual(result.returncode, 1)
        self.assertIn("truncated", result.stderr)
        self.assertEqual(self.manifest.read_text(), "previous")
        self.assertIn("conflict", self.cli("extract-package", self.root, "-o", item).stderr)

    def test_damaged_dynamic_elf_must_not_be_skipped_as_static(self):
        self.compile("ok.so")
        damaged = self.compile("archive/plugin.so")
        damaged.write_bytes(damaged.read_bytes()[:2048])
        self.manifest.write_bytes(b"original manifest")
        result = self.cli("extract-package", self.root, "-o", self.manifest)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("plugin.so", result.stderr)
        self.assertEqual(self.manifest.read_bytes(), b"original manifest")

    def test_aliases_to_input_elf_rejected_for_both_commands(self):
        item = self.compile("test.so")
        alias = self.folder/"hardlink"
        os.link(item, alias)
        old = hashlib.sha256(item.read_bytes()).digest()
        for cmd in [("extract", item), ("extract-package", self.root)]:
            result = self.cli(*cmd, "-o", alias)
            self.assertEqual(result.returncode, 1)
            self.assertIn("conflict: -o", result.stderr)
            self.assertTrue(item.samefile(alias))
            self.assertEqual(hashlib.sha256(item.read_bytes()).digest(), old)
