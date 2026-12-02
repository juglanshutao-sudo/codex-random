"""Regression probes for CLI destinations that name the same file."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class OutputTests(unittest.TestCase):
    def test_movie_and_ledger_aliases_preserve_original(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            target = d/'film.mp4'
            target.write_bytes(b'previous film')
            (d/'relative').symlink_to(target.name)
            os.link(target, d/'link')
            (d/'part').mkdir()
            for alias in (target, d/'relative', d/'link', d/'part'/'..'/'film.mp4'):
                with self.subTest(alias=alias):
                    proc = subprocess.run([sys.executable, '-B', 'film.py', 'movie', str(target),
                                           '--ledger', str(alias)], capture_output=True)
                    self.assertEqual(proc.returncode, 2)
                    self.assertIn(b'distinct files', proc.stderr)
                    self.assertEqual(target.read_bytes(), b'previous film')

    def test_board_alias_preserves_input(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            source = d/'film.mp4'
            source.write_bytes(b'original source')
            (d/'photo.jpg').symlink_to(source.name)
            proc = subprocess.run([sys.executable,'-B','film.py','board',str(source),
                                   str(d/'photo.jpg')],capture_output=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn(b'distinct files', proc.stderr)
            self.assertEqual(source.read_bytes(), b'original source')

    def test_output_cannot_contain_other_output(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)
            proc=subprocess.run([sys.executable,'-B','film.py','movie',str(d/'film.mp4'),
                                 '--ledger',str(d/'film.mp4'/'report.json')],capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertFalse((d/'film.mp4').exists())
