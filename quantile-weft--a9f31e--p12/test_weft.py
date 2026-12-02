"""Independent direct oracles and public command round-trips."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from weft import MAX_VALUE, MIN_VALUE, Matrix

HERE = Path(__file__).resolve().parent


class TestIndex(unittest.TestCase):
    def test_redirected_input_cannot_be_replaced_by_index(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / 'numbers.txt'
            source.write_text('1 2 3\n')
            with source.open() as input_file:
                result = subprocess.run([sys.executable, str(HERE / 'weft.py'), 'build', '-', str(source)],
                                        stdin=input_file, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(source.read_text(), '1 2 3\n')

    def test_oracle(self):
        for n in range(5):
            for values in product((-3, 0, 9), repeat=n):
                original = Matrix.build(values)
                data = original.encode()
                index = Matrix.decode(data)
                self.assertEqual(index.encode(), data)
                for r in range(n + 1):
                    for bound in (-4, -3, -1, 0, 4, 9, 10):
                        self.assertEqual(index.rank(r, bound), values[:r].count(bound))
                    for l in range(r + 1):
                        seq = values[l:r]
                        self.assertEqual([index.kth(l, r, i) for i in range(r - l)], sorted(seq))
                        for low in (-4, -3, 0, 8, 10):
                            self.assertEqual(index.lt(l, r, low), sum(v < low for v in seq))
                            for high in (low, low + 1, low + 12):
                                self.assertEqual(index.count(l, r, low, high),
                                                 sum(low <= v < high for v in seq))

    def test_block_edges_and_extremes(self):
        rng = random.Random(411)
        for n in (7, 8, 9, 63, 64, 65, 511, 512, 513, 1023, 1024, 1025):
            values = [rng.choice([MIN_VALUE, MAX_VALUE, rng.randrange(-22, 23)]) for _ in range(n)]
            index = Matrix.decode(Matrix.build(values).encode())
            for _ in range(40):
                l = rng.randrange(n)
                r = rng.randint(l + 1, n)
                k = rng.randrange(r - l)
                seq = values[l:r]
                self.assertEqual(index.kth(l, r, k), sorted(seq)[k])
                for bound in (MIN_VALUE - 1, MIN_VALUE, 0, MAX_VALUE, MAX_VALUE + 1):
                    self.assertEqual(index.lt(l, r, bound), sum(v < bound for v in seq))
                    self.assertEqual(index.rank(r, bound), values[:r].count(bound))
            self.assertEqual(index.count(0, n, MIN_VALUE, MAX_VALUE + 1), n)

    def test_witness(self):
        values = [12, -7, 14, -7, 28, 100, -7, 3, 28]
        keys = sorted(set(values))
        idx = Matrix.build(values)
        for k in range(7):
            rows = [keys.index(v) for v in values]
            steps = []
            result = idx.kth(1, 8, k, steps)
            left, right, residual = 1, 8, k
            code = 0
            for shift, s in zip((2, 1, 0), steps, strict=True):
                bits = [(v >> shift) & 1 for v in rows]
                self.assertEqual(s['bit'], shift)
                self.assertEqual(s['interval'], [left, right])
                self.assertEqual(s['rank1'], [sum(bits[:left]), sum(bits[:right])])
                zeros = bits[left:right].count(0)
                self.assertEqual(s['zeros_here'], zeros)
                self.assertEqual(s['zeros_total'], bits.count(0))
                b = int(residual >= zeros)
                self.assertEqual(s['branch'], b)
                next_k = residual - zeros * b
                self.assertEqual(s['k_before_after'], [residual, next_k])
                prefix = bits.count(0) if b else 0
                left, right = prefix + bits[:left].count(b), prefix + bits[:right].count(b)
                self.assertEqual(s['next'], [left, right])
                rows = [x for _, x in sorted(zip(bits, rows), key=lambda p: p[0])]
                residual, code = next_k, 2 * code + b
            self.assertEqual(result, keys[code])

    def test_bad_inputs(self):
        index = Matrix.build([1])
        for run in (lambda: index.lt(-1, 0, 0), lambda: index.count(0, 2, 0, 1),
                    lambda: index.count(0, 1, 1, 0), lambda: index.kth(0, 0, 0),
                    lambda: index.kth(0, 1, -1), lambda: Matrix.build([MAX_VALUE + 1]),
                    lambda: Matrix.build([True]), lambda: index.rank(0, 1.2)):
            with self.assertRaises(ValueError):
                run()

    def test_format_validation(self):
        data = Matrix.build([0, 1, 2]).encode()
        for blob in (data[:2], data[:-1], data + b'???', data[:-1] + bytes([data[-1] ^ 1])):
            with self.assertRaises(ValueError):
                Matrix.decode(blob)
        for offset, value, error in ((28, 0, 'increasing'), (44, 128, 'padding'),
                                     (44, 0, 'unused'), (45, 7, 'unknown')):
            body = bytearray(data[:-32])
            body[offset] = value
            with self.assertRaisesRegex(ValueError, error):
                Matrix.decode(body + sha256(body).digest())

    def test_cli(self):
        def command(*args, input=None, ok=True):
            run = subprocess.run([sys.executable, '-B', str(HERE / 'weft.py'), *args],
                                 input=input, text=True, capture_output=True)
            self.assertEqual(run.returncode, 0 if ok else 2, run.stderr)
            return run

        with TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.qwf'
            original = HERE / 'sample.txt'
            command('build', original, path)
            before = path.read_bytes()
            self.assertEqual(before, (HERE / 'evidence/sample.qwf').read_bytes())
            run = command('batch', path, input=(HERE / 'sample.queries').read_text())
            self.assertEqual([json.loads(x)['answer'] for x in run.stdout.splitlines()], [7, 5, 3, 3])
            self.assertEqual(json.loads(command('info', path).stdout)['file_bytes'], len(before))
            self.assertIn('line 2', command('build', '-', path, input='1\nxx', ok=False).stderr)
            self.assertEqual(path.read_bytes(), before)
            command('build', path, path, ok=False)
            self.assertEqual(path.read_bytes(), before)
            command('batch', path, input='lt 0 10 -1\nunknown 5\n', ok=False)
            command('kth', path, '1', '2', '1', ok=False)
            command('build', '-', path, input='')
            self.assertEqual(json.loads(command('count', path, '0', '0', '-1', '1').stdout)['answer'], 0)


if __name__ == '__main__':
    unittest.main()
