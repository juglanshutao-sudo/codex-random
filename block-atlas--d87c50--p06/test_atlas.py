import gzip
import io
import struct
import unittest
from pathlib import Path

from block_atlas import EOF, FormatError, scan
from fixtures.make import member

FIXTURES = Path(__file__).parent / 'fixtures'


class Mechanism(unittest.TestCase):
    def test_hand_boundaries(self):
        raw = (FIXTURES / 'three.bgz').read_bytes()
        self.assertEqual(gzip.decompress(raw), b'abcdEFGhijkl')
        self.assertEqual(scan(io.BytesIO(raw)), ([(32, 4), (63, 7)], 12))

    def test_header_extra_and_limit(self):
        first = member(b'A' * 65536, extra=b'XY\x02\x00ok')
        self.assertEqual(scan(io.BytesIO(first + EOF)), ([], 65536))
        with self.assertRaisesRegex(FormatError, 'BGZF limit'):
            scan(io.BytesIO(member(b'A' * 65537) + EOF))

    def test_integrity(self):
        raw = bytearray(member(b'abcd'))
        for pos, reason in [(-8, 'CRC32'), (-4, 'ISIZE'), (16, 'BSIZE|boundary')]:
            damaged = bytearray(raw)
            damaged[pos] ^= 1
            with self.subTest(pos=pos), self.assertRaisesRegex(FormatError, reason):
                scan(io.BytesIO(damaged + EOF))
        for blob in (bytes(raw), EOF[:-1], EOF + b'x', gzip.compress(b'abc'),
                     (FIXTURES / 'truncated.bgz').read_bytes()):
            with self.assertRaises(FormatError):
                scan(io.BytesIO(blob))


if __name__ == '__main__':
    unittest.main()
