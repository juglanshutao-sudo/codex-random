import json
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from passband import Band, Library, coverage, evaluate, overlaps, read_library, run


def compute(bands, values, target, good=None):
    lib = Library(bands, ['test'], [values], good or [1] * len(bands), -9999, 1)
    matches = overlaps(bands, target)
    nom = coverage(((a, b) for _, a, b, _ in matches), target)
    return evaluate(lib, values, target, matches, nom)


class TestPhysics(unittest.TestCase):
    def test_symmetry_constant_and_proof(self):
        source = [Band('L', 495, 10), Band('R', 505, 10)]
        for values, expected in [([0.2, 0.6], 0.4), ([1.13, 1.13], 1.13)]:
            report = compute(source, values, Band('t', 500, 20))
            self.assertEqual(report['status'], 'full')
            self.assertAlmostEqual(expected, report['value'])
            self.assertEqual([0.5, 0.5], [s['weight'] for s in report['sources']])
            self.assertAlmostEqual(expected, sum(s['contribution'] for s in report['sources']))

    def test_overlap_union_and_missing(self):
        source = [Band('wide', 500, 20), Band('narrow', 502, 8)]
        target = Band('T', 500, 20)
        full = compute(source, [1, 2], target)
        self.assertEqual(full['valid'], {'length_fraction': 1, 'response_fraction': 1})
        for mask, value in [([0, 1], 5), ([1, 1], math.nan), ([1, 1], -9999)]:
            masked = compute(source, [value, 2], target, mask)
            self.assertEqual(masked['status'], 'partial')
            self.assertEqual(masked['value'], 2)
            self.assertEqual(masked['valid']['length_fraction'], 0.4)
            self.assertGreater(masked['valid']['response_fraction'], 0.4)
            self.assertEqual(masked['nominal'], full['nominal'])
        self.assertEqual(compute(source, [math.nan, -9999], target)['status'], 'no_valid_data')

    def test_touch_and_outside(self):
        for c in [510, 515]:
            report = compute([Band('x', c, 10)], [3], Band('t', 500, 10))
            self.assertIsNone(report['value'])
            self.assertEqual(report['status'], 'no_overlap')


class TestEnvi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.hdr = self.root / 'pair.hdr'
        self.sli = self.root / 'pair.sli'
        self.target = self.root / 'sensor.csv'
        self.target.write_text('name,center,fwhm,unit\nt,0.500,0.020,µm\n')

    def write(self, dtype, endian, unit):
        c, w = ('495, 505', '10, 10') if unit == 'nm' else ('0.495,0.505', '0.01,0.01')
        self.hdr.write_text(f'''ENVI
file type = ENVI Spectral Library
samples = 2
lines = 2
bands = 1
header offset = 3
data type = {4 if dtype == 'f' else 5}
interleave = bsq
byte order = {0 if endian == '<' else 1}
wavelength units = {unit}
wavelength = {{{c}}}
fwhm = {{{w}}}
''')
        self.sli.write_bytes(b'xxx' + struct.pack(endian + '4' + dtype, 0.25, 0.5, 0.5, 0.75))

    def test_layout_units(self):
        for dtype in 'fd':
            for endian in '<>':
                for unit in ('nm', 'µm'):
                    with self.subTest(dtype=dtype, endian=endian, unit=unit):
                        self.write(dtype, endian, unit)
                        result = run(self.hdr, self.target)
                        self.assertEqual([r['bands'][0]['value'] for r in result['spectra']], [0.375, 0.625])

    def test_reject(self):
        self.write('f', '>', 'nm')
        bad = self.root / 'external.csv'
        bad.write_text('name,center,fwhm,unit\na,496,10,nm\nb,505,10,nm\n')
        with self.assertRaisesRegex(ValueError, '对齐'):
            read_library(self.hdr, band_table=bad)
        self.sli.write_bytes(self.sli.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, '字节'):
            read_library(self.hdr)
        self.hdr.write_text(self.hdr.read_text().replace('= nm', '= (unknown)'))
        with self.assertRaisesRegex(ValueError, '单位'):
            read_library(self.hdr)

    def test_demo_consistency(self):
        example = ROOT / 'examples'
        actual = run(example / 'teaching.hdr', example / 'targets.csv')
        self.assertEqual(actual, json.loads((example / 'demo.json').read_text()))
        a, b = actual['spectra']
        self.assertEqual([r['status'] for r in a['bands']], ['full', 'partial', 'no_valid_data', 'no_overlap'])
        self.assertEqual(b['bands'][0]['status'], 'partial')
