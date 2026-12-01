import gzip
import io
import struct
import tempfile
import unittest
from pathlib import Path

from block_atlas import EOF, FormatError, encode_index, extract, scan, verify
from fixtures.make import member

SMALL = (Path(__file__).parent / 'fixtures/three.bgz').read_bytes()


class Append(unittest.TestCase):
    def test_append_and_foreign_sidecar(self):
        archive = SMALL + SMALL
        expected = [(32, 4), (63, 7), (124, 12), (156, 16), (187, 19)]
        self.assertEqual(scan(io.BytesIO(archive)), (expected, 24))
        foreign = struct.pack('<11Q', 5, 32, 4, 63, 7, 124, 12, 156, 16, 187, 19)
        with tempfile.TemporaryFile() as idx:
            idx.write(foreign)
            idx.seek(0)
            self.assertEqual(verify(io.BytesIO(archive), idx), (5, 24))
            original = gzip.decompress(archive)
            for start in range(25):
                for end in range(start, 25):
                    idx.seek(0)
                    out = io.BytesIO()
                    extract(io.BytesIO(archive), idx, start, end - start, out)
                    self.assertEqual(out.getvalue(), original[start:end])

    def test_leading_consecutive_and_trailing_empty_members(self):
        other_empty = member(b'', extra=b'XY\0\0')
        raw = EOF + other_empty + member(b'XY') + EOF + other_empty + EOF
        self.assertEqual(scan(io.BytesIO(raw)), ([], 2))
        for blob, expected in [(raw, b'XY'), (EOF + other_empty + EOF, b'')]:
            with tempfile.TemporaryFile() as idx:
                idx.write(encode_index([]))
                for start in range(len(expected) + 1):
                    idx.seek(0)
                    out = io.BytesIO()
                    extract(io.BytesIO(blob), idx, start, len(expected) - start, out)
                    self.assertEqual(out.getvalue(), expected[start:])

    def test_invalid_empty_members_and_junk(self):
        corrupted = bytearray(SMALL + SMALL)
        corrupted[96 + 20] ^= 0x80  # CRC32 of first copy's inner empty marker
        with self.assertRaisesRegex(FormatError, 'CRC32'):
            scan(io.BytesIO(corrupted))
        with tempfile.TemporaryFile() as idx:
            pairs, _ = scan(io.BytesIO(SMALL + SMALL))
            idx.write(encode_index(pairs))
            idx.seek(0)
            with self.assertRaisesRegex(FormatError, 'CRC32'):
                extract(io.BytesIO(corrupted), idx, 10, 5, io.BytesIO())
        for broken in (SMALL + b'x' + SMALL, SMALL + member(b'', extra=b'XY\0\0')):
            with self.assertRaises(FormatError):
                scan(io.BytesIO(broken))
