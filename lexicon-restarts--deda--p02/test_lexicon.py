from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import zlib
from lexicon import build, Lexicon, U32


class FormatTests(unittest.TestCase):
    def test_lookup(self):
        rng = random.Random(11)
        words = sorted({b'', b'a', b'ab', b'abc', '天文'.encode(), b'z'*65535}
                       | {rng.randbytes(rng.randrange(8)) for _ in range(123)})
        for mode in (True, False):
            for k in (1, 3, 16, 500):
                ix = Lexicon(build(words, k, mode))
                for i, word in enumerate(words):
                    found, cost = ix.lookup(word)
                    self.assertEqual(found, i)
                    self.assertLess(cost.sequential, k)
                    self.assertGreaterEqual(cost.restored_bytes, len(word))
                for word in (b'\x00\xff'*9, b'zz', b'\xff'*15):
                    self.assertIsNone(ix.lookup(word)[0])
                self.assertIsNone(Lexicon(build([], k, mode)).lookup(b'a')[0])

    def test_break_even(self):
        for shared, expected_delta in [(3, 1), (4, 0), (5, -1)]:
            keys = [b'a' * shared + end for end in (b'b', b'c')]
            self.assertEqual(len(build(keys, 2, True)) - len(build(keys, 2, False)),
                             expected_delta)

    def test_cli_reject_preserves_output(self):
        cli = Path(__file__).with_name('lexicon.py').resolve()
        with TemporaryDirectory() as folder:
            src, out = Path(folder) / 'terms', Path(folder) / 'dict'
            out.write_bytes(b'previous')
            for content, k in [(b'abc', '0'), (bytes([255]), '2'), (b'a'*65536, '3')]:
                src.write_bytes(content)
                result = subprocess.run([sys.executable, '-B', cli, 'build', src, out,
                                         '--interval', k], capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn(b'Traceback', result.stderr)
                self.assertEqual(out.read_bytes(), b'previous')
            result = subprocess.run([sys.executable, '-B', cli, 'get', out, 'x'],
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'truncated header', result.stderr)

    def test_reject_invalid(self):
        for words, k in (([b'a']*2, 1), ([b'b', b'a'], 2), ([b'a'*65536], 1), ([], 0)):
            with self.assertRaises(ValueError):
                build(words, k, True)
        blob = build([b'a', b'ab'], 2, True)
        for modified in (blob[:-1], b'', blob + b'q', b'ABCD' + blob[4:]):
            with self.assertRaises(ValueError):
                Lexicon(modified)
        for loc in (17, 21, 23, 26):
            modified = bytearray(blob)
            modified[loc] = 250
            modified[13:17] = U32.pack(zlib.crc32(modified[17:], zlib.crc32(modified[:13])))
            with self.assertRaises(ValueError):
                Lexicon(modified)


if __name__ == '__main__':
    unittest.main()
