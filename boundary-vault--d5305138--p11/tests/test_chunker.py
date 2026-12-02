import hashlib
import json
from pathlib import Path
import subprocess
import unittest

from oracle import GEAR, boundaries, fixture

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'boundary_vault/_bin/bv-chunker'


def native(data, mode='fastcdc', buffer=65536, extra=()):
    p = subprocess.run([str(BIN), '--emit', 'boundaries', '--mode', mode,
                        '--read-buffer', str(buffer), *extra], input=data, capture_output=True)
    if p.returncode:
        raise AssertionError(p.stderr.decode())
    pairs = [tuple(map(int, row.split())) for row in p.stdout.splitlines()]
    offset = 0
    for start, length in pairs:
        assert offset == start
        offset += length
    assert offset == len(data)
    return [length for _, length in pairs]


class ChunkerOracle(unittest.TestCase):
    def test_fixed_known_answers(self):
        self.assertEqual(native(b'', 'fixed'), [])
        self.assertEqual(native(b'a' * 20000, 'fixed'), [8192, 8192, 3616])

    def test_frozen_known_answers(self):
        known = json.loads((ROOT / 'tests/fixtures/known-answer.json').read_text())
        data = fixture(known['length'])
        self.assertEqual(hashlib.sha256(data).hexdigest(), known['input_sha256'])
        self.assertEqual(list(GEAR[:3]), known['gear_first_three'])
        for mode in ('fixed', 'gear', 'fastcdc'):
            for buffer in (1, 7, 4096, 8191, 65536):
                self.assertEqual(native(data, mode, buffer), known['lengths'][mode])

    def test_independent_polynomial_oracle_prefix_and_deletion(self):
        base = fixture(48001)
        for data in (base, b'inserted-prefix!' + base, base[137:]):
            for mode in ('gear', 'fastcdc'):
                self.assertEqual(native(data, mode, 31), boundaries(data, mode))

    def test_empty_short_periodic_and_maximum(self):
        for data in (b'', b'a', b'x' * 2048, b'\0' * 2049,
                     bytes(range(256)) * 270, b'\0' * 200000):
            sizes = native(data, buffer=7)
            self.assertEqual(sizes, native(data, buffer=65536))
            self.assertTrue(all(2048 <= n <= 65536 for n in sizes[:-1]))
            self.assertTrue(not sizes or 1 <= sizes[-1] <= 65536)
        self.assertEqual(native(b'\0' * 200000), [65536, 65536, 65536, 3392])

    def test_parameter_validation_and_other_targets(self):
        for args in (('--mode', 'unknown'), ('--avg', '1000'), ('--min', '-1'),
                     ('--read-buffer', '0'), ('--normalization', '4')):
            p = subprocess.run([str(BIN), *args], input=b'', capture_output=True)
            self.assertNotEqual(p.returncode, 0)
        data = fixture(40000)
        args = ('--min', '1024', '--avg', '4096', '--max', '16384')
        a = native(data, extra=args)
        self.assertEqual(a, native(data, buffer=1, extra=args))
        self.assertTrue(all(1024 <= n <= 16384 for n in a[:-1]))


if __name__ == '__main__':
    unittest.main()
