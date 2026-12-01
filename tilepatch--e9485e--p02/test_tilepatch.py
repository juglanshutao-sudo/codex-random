import io
import random
import unittest
from tilepatch import Archive, encode, pack_tile, unpack_tile

class TileTests(unittest.TestCase):
    def test_golden(self):
        row = [0,1,2,3,4,5,6,32767]
        expected = bytes.fromhex('01 02 01 00 a8 aa 07 00 fc 3f')
        self.assertEqual(pack_tile(row, 8, 'tilepatch'), expected)
        self.assertEqual(unpack_tile(expected, 8, 1), row)

    def test_modes_and_windows(self):
        rng = random.Random(19)
        for signed in (False, True):
            rows = [[rng.randrange(65536) - (32768 if signed else 0)
                     for x in range(17)] for y in range(13)]
            for method in ('tilepatch','nopatch','raw','zlib','predzlib'):
                with self.subTest(signed=signed,method=method):
                    file = io.BytesIO(encode(rows, 8, signed, method))
                    a = Archive(file)
                    startup = a.bytes_read
                    self.assertEqual(a.read(9,1,12,2), [rows[1][9:12]])
                    self.assertEqual(a.tiles_read, 1)
                    self.assertLess(a.bytes_read, len(file.getvalue()))
                    self.assertGreater(a.bytes_read, startup)
                    self.assertEqual(a.read(7,7,11,10),[r[7:11] for r in rows[7:10]])
                    self.assertEqual(a.read(),rows)

    def test_corruption(self):
        original = encode([[17]*17 for _ in range(17)], 8)
        for index in (0, 7, 21, len(original)-1):
            bad=bytearray(original)
            bad[index] ^= 255
            with self.assertRaises(ValueError):
                Archive(io.BytesIO(bad)).read()

    def test_regimes_and_boundaries(self):
        for rows in ([[65535]], [[32767,-32768,32767]], [[0]*19]*13,
                     [[x*60+y*21 for x in range(27)] for y in range(19)]):
            a = Archive(io.BytesIO(encode(rows,8,any(v<0 for r in rows for v in r))))
            self.assertEqual(a.read(),rows)
            with self.assertRaises(ValueError):
                a.read(-1,0,1,1)

if __name__ == '__main__':
    unittest.main()
