import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

from geometry import membership_runs, row_spans
from overlap import analyze, probe
from roi_reader import decode, read_regions

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'examples' / 'RoiSet.zip'


class OverlapTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.out = self.dir / 'result'
        with zipfile.ZipFile(EXAMPLE) as f:
            self.polygon = f.read('03-wedge.roi')
            self.rect = f.read('01-field.roi')

    def test_every_example_pixel_and_invariants(self):
        report = analyze(EXAMPLE, 12, 9, self.out)
        for y in range(9):
            for x in range(12):
                expected = []
                if x < 9 and 1 <= y < 8:
                    expected.append(1)
                if ((1 <= x < 8 and 2 <= y < 5) or
                        (5 <= x < 8 and 5 <= y < 7)):
                    expected.append(2)
                if x >= 3 and x + y < 9:
                    expected.append(3)
                found = probe(self.out, x, y)
                self.assertEqual([s['id'] for s in found['sources']], expected, (x, y))
        self.assertEqual(report['overlapping'], 33)
        self.assertEqual(report['depth'], {0: 39, 1: 36, 2: 24, 3: 9})
        self.assertEqual(sum(s['pixels'] for s in report['sources']), 111)
        self.assertEqual(report['sources'][3]['pixels'], 0)
        self.assertEqual(report['sources'][1]['name'], report['sources'][2]['name'])
        self.assertNotEqual(report['sources'][1]['sha256'], report['sources'][2]['sha256'])

    def test_single_roi_and_all_background(self):
        roi = ROOT / 'examples' / 'wedge.roi'
        self.assertEqual(read_regions(roi)[0].name, '复核轮廓')
        report = analyze(roi, 1, 1, self.out)
        self.assertEqual(report['covered'], 0)
        self.assertEqual(probe(self.out, 0, 0)['sources'], [])

    def test_touching_edges_and_sides_of_a_notch(self):
        points = ((0, 0), (6, 0), (6, 5), (4, 5),
                  (4, 2), (2, 2), (2, 5), (0, 5))
        self.assertEqual(list(row_spans(points, 3, 6)), [(0, 2), (4, 6)])
        self.assertEqual(list(row_spans(tuple(reversed(points)), 3, 6)), [(0, 2), (4, 6)])
        self.assertEqual(list(membership_runs([(2, 0, 2), (3, 2, 3)], 4)),
                         [(0, 2, (2,)), (2, 3, (3,)), (3, 4, ())])

    def test_invalid_formats(self):
        for offset, fmt, value in [(4, '>H', 100), (6, 'B', 2), (48, '>H', 1),
                                   (50, '>H', 128), (50, '>H', 1), (36, '>I', 7),
                                   (60, '>I', 256), (16, '>H', 999)]:
            data = bytearray(self.polygon)
            struct.pack_into(fmt, data, offset, value)
            with self.subTest(offset=offset, value=value), self.assertRaises(ValueError):
                decode(data, 'bad.roi')
        for data in [b'', self.rect[:35], b'BAD!' + self.rect[4:]]:
            with self.assertRaises(ValueError):
                decode(data, 'bad.roi')
        data = bytearray(self.rect)
        struct.pack_into('>H', data, 54, 3)
        with self.assertRaisesRegex(ValueError, 'rounded'):
            decode(data, 'bad.roi')

    def test_plane_mismatch_and_no_partial_output(self):
        archive = self.dir / 'mixed.zip'
        altered = bytearray(self.rect)
        struct.pack_into('>i', altered, 56, 2)
        with zipfile.ZipFile(archive, 'w') as f:
            f.writestr('1.roi', self.rect)
            f.writestr('2.roi', altered)
        with self.assertRaisesRegex(ValueError, 'mixed'):
            analyze(archive, 12, 9, self.out)
        self.assertFalse(self.out.exists())
        self.assertFalse(list(self.dir.glob('.roi-sheet-*')))

    def test_probe_bad_coordinate_and_truncation(self):
        analyze(EXAMPLE, 12, 9, self.out)
        with self.assertRaisesRegex(ValueError, 'outside'):
            probe(self.out, -1, 0)
        file = self.out / 'labels.tif'
        file.write_bytes(file.read_bytes()[:-2])
        with self.assertRaisesRegex(ValueError, 'size'):
            probe(self.out, 0, 0)

    def test_cli_on_error_and_success_and_refuses_overwrite(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / 'overlap.py'), *map(str, args)],
                                  capture_output=True, text=True)
        self.assertEqual(run('render', EXAMPLE, -1, 4, self.out).returncode, 2)
        self.assertEqual(run('render', EXAMPLE, 12, 9, self.out).returncode, 0)
        self.assertEqual(run('render', EXAMPLE, 12, 9, self.out).returncode, 2)
        at = run('probe', self.out, 3, 2)
        self.assertEqual(at.returncode, 0)
        self.assertEqual(len(json.loads(at.stdout)['sources']), 3)


if __name__ == '__main__':
    unittest.main()
