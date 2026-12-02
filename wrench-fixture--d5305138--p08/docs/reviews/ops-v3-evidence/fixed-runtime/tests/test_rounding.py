"""P08-OPS-V3-001: independent tight-bound and accepted-input regressions."""
from fractions import Fraction
import json
import math
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from wrench_fixture.certified import _sqrt_upper

ROOT = Path(__file__).resolve().parents[1]


class UpwardSquareRoot(unittest.TestCase):
    def assert_tight(self, value, result):
        """Check inequalities only; no production rounding algorithm reused."""
        self.assertTrue(math.isfinite(result))
        self.assertGreaterEqual(result, 0)
        self.assertGreaterEqual(Fraction.from_float(result)**2, value)
        if result:
            previous = Fraction.from_float(math.nextafter(result, -math.inf))
            self.assertLess(previous**2, value)

    def test_zero_and_exact_squares_across_binary64_range(self):
        values = [0.0, math.ulp(0.0), 2*math.ulp(0.0),
                  math.nextafter(sys.float_info.min, 0), sys.float_info.min,
                  math.nextafter(sys.float_info.min, math.inf), 1e-300, 1e-200,
                  1e-100, 0.5, 1.0, 2.0, 1e200, 1e300,
                  math.nextafter(sys.float_info.max, 0), sys.float_info.max]
        for expected in values:
            with self.subTest(expected=expected):
                value = Fraction.from_float(expected)**2
                result = _sqrt_upper(value)
                self.assertEqual(result, expected)
                self.assert_tight(value, result)

    def test_between_adjacent_floats_rounds_to_the_upper_one(self):
        random_bits = random.Random(813001)
        bits = [0, 1, 2, 0x000fffffffffffff, 0x0010000000000000,
                0x3fefffffffffffff, 0x3ff0000000000000, 0x7feffffffffffffe]
        bits += [random_bits.randrange(0x7fefffffffffffff) for _ in range(192)]
        for raw in bits:
            lower = struct.unpack('>d', struct.pack('>Q', raw))[0]
            upper = math.nextafter(lower, math.inf)
            a, b = Fraction.from_float(lower)**2, Fraction.from_float(upper)**2
            for weight in (Fraction(1, 3), Fraction(1, 2), Fraction(2, 3)):
                with self.subTest(raw=raw, weight=weight):
                    value = a + weight*(b-a)
                    result = _sqrt_upper(value)
                    self.assertEqual(result, upper)
                    self.assert_tight(value, result)

    def test_value_below_the_smallest_subnormal_square_stays_positive(self):
        value = Fraction(1, 1 << 10000)
        result = _sqrt_upper(value)
        self.assertEqual(result, math.ulp(0.0))
        self.assert_tight(value, result)

    def test_squared_input_may_overflow_float_while_its_root_is_finite(self):
        value = Fraction(10**600)
        result = _sqrt_upper(value)
        self.assert_tight(value, result)
        self.assertGreaterEqual(result, 1e300)

    def test_no_finite_bound_is_an_explicit_overflow(self):
        largest = Fraction.from_float(sys.float_info.max)
        for value in (largest**2 + 1, Fraction(1 << 4096)):
            with self.subTest(value_bits=value.numerator.bit_length()):
                with self.assertRaises(OverflowError):
                    _sqrt_upper(value)

    def test_negative_and_nonfinite_inputs_are_rejected(self):
        for value in (Fraction(-1), float('nan'), float('inf'), -float('inf')):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    _sqrt_upper(value)

    def test_tiny_legal_capacity_finishes_and_reopens_a_nonzero_bound(self):
        # A float(value)-before-sqrt regression would time out on 1e-200/1e-300.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for cap in (1e-100, 1e-200, 1e-300, math.ulp(0.0), sys.float_info.min):
                with self.subTest(capacity=cap):
                    raw = dict(schema_version=1, name='Tiny finite capacity',
                               units=dict(position='m', force='N', moment='N*m'),
                               contacts=[dict(id='single', position=[0, 0], normal=[1, 0],
                                              mu=0, normal_cap=cap)],
                               load_cases=[dict(id='zero', wrench=[0, 0, 0])])
                    source = root/'design.json';source.write_text(json.dumps(raw))
                    output = root/'out'
                    args = [sys.executable, '-m', 'wrench_fixture', 'refine', str(source),
                            '--budget', '1', '--tolerance', '0', '--no-render', '--out', str(output)]
                    try:
                        process = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=4)
                    except subprocess.TimeoutExpired:
                        self.fail(f'accepted capacity {cap} did not complete within 4 seconds')
                    self.assertEqual(process.returncode, 3, process.stderr)
                    report = json.loads((output/'certificate.json').read_text())
                    audit = json.loads((output/'replay.json').read_text())
                    self.assertTrue(audit['passed'])
                    self.assertEqual(report['status'], 'budget_exhausted')
                    self.assertFalse(report['target_met'])
                    exact = Fraction.from_float(cap)**2
                    self.assertEqual(Fraction(report['hausdorff_squared_upper_exact']), exact)
                    self.assertEqual(report['hausdorff_upper_n'], cap)
                    self.assert_tight(exact, report['hausdorff_upper_n'])

    def test_default_render_keeps_tiny_positive_error_and_force_segment_visible(self):
        from wrench_fixture.model import Design
        from wrench_fixture.certified import adaptive_domain
        from wrench_fixture.adaptive_render import render_adaptive
        import matplotlib.pyplot as plt
        with tempfile.TemporaryDirectory() as temporary:
            for cap in (1e-200, math.ulp(0.0)):
                with self.subTest(capacity=cap):
                    design = Design.from_dict(dict(schema_version=1, name='Tiny rendered capacity',
                        units=dict(position='m', force='N', moment='N*m'),
                        contacts=[dict(id='single', position=[0, 0], normal=[1, 0], mu=0, normal_cap=cap)],
                        load_cases=[dict(id='zero', wrench=[0, 0, 0])]))
                    report = adaptive_domain(design, tolerance=0, budget=1)
                    plt.close('all')
                    # Keep the actual saved figure alive only for artist/pixel inspection.
                    with patch('matplotlib.pyplot.close'):
                        render_adaptive(design, report, temporary)
                        fig = plt.gcf()
                    try:
                        history = next(a for a in fig.axes if a.get_title(loc='left').startswith('03'))
                        values = history.lines[0].get_ydata()
                        self.assertTrue(all(y > 0 for y in values))
                        top = history.transData.transform((0, max(values)))[1]
                        zero = history.transData.transform((0, 0))[1]
                        self.assertGreater(abs(top-zero), 10)
                        force = next(a for a in fig.axes if a.get_title(loc='left').startswith('02'))
                        line = force.lines[0]
                        pixels = force.transData.transform(list(zip(line.get_xdata(), line.get_ydata())))
                        self.assertGreater(math.dist(pixels[0], pixels[-1]), 10)
                        self.assertTrue(any('BUDGET EXHAUSTED' in x.get_text() for x in fig.texts))
                        self.assertTrue((Path(temporary)/'adaptive.png').is_file())
                        self.assertTrue((Path(temporary)/'adaptive.svg').is_file())
                    finally:
                        plt.close(fig)


if __name__ == '__main__':
    unittest.main()
