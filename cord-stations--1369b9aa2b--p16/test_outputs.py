import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from outputs import publish


class OutputTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.src = self.dir/"hem.json"
        self.src.write_bytes(Path("examples/hem.json").read_bytes())
        self.pdf = self.dir/"stations.svg"
        self.json = self.dir/"receipt.json"

    def run_cli(self, *args):
        return subprocess.run([sys.executable,"-B","cord.py",self.src,*args],capture_output=True)

    def test_same_path(self):
        self.assertEqual(self.run_cli("--svg",self.pdf,"--json",self.pdf).returncode,2)
        self.assertFalse(self.pdf.exists())

    def test_source_aliases(self):
        hard = self.dir/"hard"
        sym = self.dir/"sym"
        os.link(self.src,hard)
        sym.symlink_to(self.src)
        for path in (self.src,hard,sym):
            with self.subTest(path=path):
                self.assertEqual(self.run_cli("--json",path).returncode,2)
                self.assertEqual(path.read_bytes(),Path("examples/hem.json").read_bytes())

    def test_output_aliases(self):
        self.pdf.touch()
        os.link(self.pdf,self.json)
        self.assertEqual(self.run_cli("--json",self.json,"--svg",self.pdf).returncode,2)
        self.assertEqual(self.pdf.read_bytes(),b'')
        self.json.unlink()
        self.json.symlink_to(self.pdf)
        self.pdf.unlink()   # both destinations now resolve to same future file
        self.assertEqual(self.run_cli("--json",self.json,"--svg",self.pdf).returncode,2)
        self.assertFalse(self.pdf.exists())

    def test_missing_second_parent(self):
        for previous in (None,"existing"):
            if previous:
                self.pdf.write_text(previous)
            result = self.run_cli("--json",self.dir/"missing"/"r","--svg",self.pdf)
            self.assertEqual(result.returncode,2)
            self.assertEqual(self.pdf.read_text() if self.pdf.exists() else None,previous)
            self.assertFalse(list(self.dir.glob(".cord-*")))

    def test_second_replace_failure(self):
        original = os.replace
        self.json.write_text("旧回执")
        def interrupted(src,dst):
            if dst == self.json:
                raise OSError("模拟磁盘错误")
            original(src,dst)
        for previous in (None,"旧图"):
            if previous:
                self.pdf.write_text(previous)
            with patch('outputs.os.replace',side_effect=interrupted), self.assertRaises(OSError):
                publish(self.src,[(self.pdf,"新图"),(self.json,"新回执")])
            self.assertEqual(self.pdf.read_text() if self.pdf.exists() else None,previous)
            self.assertEqual(self.json.read_text(),"旧回执")
            self.assertFalse(list(self.dir.glob(".cord-*")))

    def test_separate_pair_matches_v1(self):
        self.json.write_text("旧回执")
        self.pdf.write_text("旧图")
        self.assertEqual(self.run_cli("--json",self.json,"--svg",self.pdf).returncode,0)
        self.assertEqual(self.json.read_bytes(),Path("examples/hem.receipt.json").read_bytes())
        self.assertEqual(self.pdf.read_bytes(),Path("examples/hem.svg").read_bytes())
