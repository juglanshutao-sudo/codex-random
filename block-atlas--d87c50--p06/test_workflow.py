import gzip
import io
import itertools
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from block_atlas import EOF, encode_index, extract, scan, verify

HERE = Path(__file__).parent
ARCHIVE = HERE / 'fixtures' / 'three.bgz'


def cli(*args):
    return subprocess.run([sys.executable, '-B', str(HERE / 'block_atlas.py'), *map(str, args)],
                          capture_output=True)


class Workflow(unittest.TestCase):
    def test_every_interval_and_terminal_variant(self):
        data = gzip.decompress(ARCHIVE.read_bytes())
        with ARCHIVE.open('rb') as source, tempfile.TemporaryFile() as index:
            pairs, _ = scan(source)
            terminal = (ARCHIVE.stat().st_size - len(EOF), len(data))
            for candidate in (pairs, pairs + [terminal]):
                index.seek(0)
                index.write(encode_index(candidate))
                index.seek(0)
                self.assertEqual(verify(source, index), (2, 12))
                for start, end in itertools.combinations_with_replacement(range(len(data) + 1), 2):
                    out = io.BytesIO()
                    index.seek(0)
                    extract(source, index, start, end - start, out)
                    self.assertEqual(out.getvalue(), data[start:end])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            idx, out = (Path(folder) / name for name in ('user.gzi', 'slice.bin'))
            self.assertEqual(cli('index', ARCHIVE, '-i', idx).returncode, 0)
            self.assertEqual(idx.read_bytes(), struct.pack('<5Q', 2, 32, 4, 63, 7))
            self.assertEqual(cli('verify', ARCHIVE, '-i', idx).returncode, 0)
            self.assertEqual(cli('slice', ARCHIVE, 3, 6, '-i', idx).stdout, b'dEFGhi')
            self.assertEqual(cli('slice', ARCHIVE, 7, 2, '-i', idx, '-o', out).returncode, 0)
            self.assertEqual(out.read_bytes(), b'hi')
            empty = cli('slice', ARCHIVE, 12, 0, '-i', idx)
            self.assertEqual((empty.returncode, empty.stdout), (0, b''))
            for start, length in [(13, 0), (11, 2), (-1, 2), (1, -2)]:
                fail = cli('slice', ARCHIVE, start, length, '-i', idx, '-o', out)
                self.assertNotEqual(fail.returncode, 0)
                self.assertEqual(out.read_bytes(), b'hi')
            self.assertNotEqual(cli('slice', ARCHIVE, 3, 100, '-i', idx).returncode, 0)
            self.assertNotEqual(cli('slice', ARCHIVE, 3, 3, '-i', idx, '-o', idx).returncode, 0)
            saved = idx.read_bytes()
            self.assertNotEqual(cli('index', HERE/'fixtures/truncated.bgz', '-i', idx).returncode, 0)
            self.assertEqual(idx.read_bytes(), saved)
            for malformed in (HERE/'fixtures/bad-length.gzi',):
                self.assertIn(b'index length', cli('verify', ARCHIVE, '-i', malformed).stderr)
            idx.write_bytes(struct.pack('<5Q', 2, 32, 5, 63, 7))
            self.assertIn(b'boundaries disagree', cli('verify', ARCHIVE, '-i', idx).stderr)
