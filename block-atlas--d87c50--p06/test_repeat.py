import io
import tempfile
import unittest
from pathlib import Path

from test_workflow import ARCHIVE, cli


class Repeat(unittest.TestCase):
    def test_order_and_failure_atomicity(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'result'
            result = cli('slice', ARCHIVE, 7, 2, '--also', 3, 6, '--also', 12, 0, '--also', 0, 3)
            self.assertEqual((result.returncode, result.stdout), (0, b'hidEFGhiabc'))
            target.write_bytes(b'old')
            fail = cli('slice', ARCHIVE, 0, 2, '--also', 11, 2, '-o', target)
            self.assertNotEqual(fail.returncode, 0)
            self.assertEqual(target.read_bytes(), b'old')
            fail = cli('slice', ARCHIVE, 0, 2, '--also', 11, 2)
            self.assertNotEqual(fail.returncode, 0)
            self.assertEqual(fail.stdout, b'')

    def test_reusable_reader_after_failed_range(self):
        from block_atlas import FormatError, RangeReader
        with ARCHIVE.open('rb') as source, Path(str(ARCHIVE) + '.gzi').open('rb') as index:
            reader = RangeReader(source, index)
            with self.assertRaises(FormatError):
                reader.extract(11, 3, io.BytesIO())
            for start, length, expected in [(10, 2, b'kl'), (3, 6, b'dEFGhi'), (1, 2, b'bc')]:
                output = io.BytesIO()
                reader.extract(start, length, output)
                self.assertEqual(output.getvalue(), expected)
