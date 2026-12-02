import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLI = ROOT / 'mesh_hem.py'
QUAD = b'v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\n'


class AuditTests(unittest.TestCase):
    def invoke(self, path, *args):
        return subprocess.run([sys.executable, '-B', str(CLI), str(path), *map(str, args)],
                              text=True, capture_output=True)

    def audit(self, data, *options):
        with tempfile.TemporaryDirectory() as tmp:
            mesh = Path(tmp) / 'input.obj'
            out = Path(tmp) / 'report.json'
            mesh.write_bytes(data)
            result = self.invoke(mesh, *options, '-o', out)
            self.assertTrue(out.exists(), result.stderr)
            report = json.loads(out.read_bytes())
            self.assertEqual(report['source']['sha256'], hashlib.sha256(data).hexdigest())
            return result, report

    def test_relative_indices_at_face_time_own_attribute_pools_and_continuation(self):
        data = QUAD + (b'vt 0 0\nvt 1 0\nvn 0 0 1\no collar\ng band shell\n'
                       b'f -4/-2/-1 -3/2/1 \\\n -2/1/1 -1/-1/1 # quad\nv 8 8 8\n')
        result, r = self.audit(data, '--allow-boundary')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(r['faces']['1'], {'vertices': [1, 2, 3, 4], 'lines': [10, 11],
                                           'object': 'collar', 'groups': ['band', 'shell']})
        self.assertEqual(r['summary']['boundary'], 4)
        self.assertEqual(r['vertices']['4']['xyz'], [0, 1, 0])

    def test_invalid_records_reserve_ordinals_and_do_not_leak_partial_face(self):
        result, r = self.audit(QUAD + b'v invalid\nf 1 2 5\nf 2 3 2\nf 1 2 3 4\n')
        self.assertEqual(result.returncode, 2)
        self.assertEqual([d['line'] for d in r['diagnostics']], [5, 6, 7])
        self.assertEqual(list(r['faces']), ['3'])
        self.assertEqual(r['summary']['edges'], 4)
        self.assertEqual(r['status'], 'partial')

    def test_syntax_zero_attribute_bounds_and_empty_geometry(self):
        for face in [b'0 2 3', b'1/ 2 3', b'1//-1 2 3', b'1/7/1 2 3',
                     b'1 2', b'1 2 3 1', b'1 2 4/1/1/9', b'1 2 9']:
            with self.subTest(face=face):
                result, r = self.audit(QUAD + b'f ' + face)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(r['faces'], {})
                self.assertEqual(r['diagnostics'][0]['line'], 5)

    def test_status_and_readable_locations(self):
        result, r = self.audit(QUAD + b'f 1 2 3\nf 1 2 4\n', '--allow-boundary')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(r['summary']['same_direction'], 1)
        self.assertIn('f1@5', result.stdout)
        self.assertIn('f2@6', result.stdout)

    def test_no_faces_is_incomplete(self):
        result, r = self.audit(QUAD + b'l 1 2\n')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(r['status'], 'partial')

    def test_input_output_alias_and_decoding_fail_without_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            mesh = Path(tmp) / 'model.obj'
            mesh.write_bytes(QUAD)
            result = self.invoke(mesh, '-o', mesh)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(mesh.read_bytes(), QUAD)
            mesh.write_bytes(b'\xff')
            out = Path(tmp) / 'report.json'
            out.write_text('keep')
            result = self.invoke(mesh, '-o', out)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(out.read_text(), 'keep')
            self.assertNotIn('Traceback', result.stderr)

    def test_all_numeric_pools_reject_non_obj_floats_and_keep_slots(self):
        data = ('v 1_0 0 0\nv +0.0 1. .0\nv 2e-1 0 -3E+0\nv 1 1 0\n'
                'vt ０ 0\nvt .5\nvn 0 0 1_0\nvn 0 0 1e0\n'
                'f 1 2 3\nf 2/1 3/2 4/2\nf 2//1 3//2 4//2\n'
                'f -3/-1/-1 -2/2/2 -1/2/2\n').encode()
        result, r = self.audit(data, '--allow-boundary')
        self.assertEqual(result.returncode, 2)
        self.assertEqual([d['line'] for d in r['diagnostics']], [1, 5, 7, 9, 10, 11])
        self.assertEqual(list(r['faces']), ['4'])
        self.assertNotIn('1', r['vertices'])
        self.assertIn('1_0', r['diagnostics'][0]['message'])

    def test_each_face_requires_one_corner_format(self):
        attrs = b'vt 0 0\nvn 0 0 1\n'
        for first in [b'1 2/1 3', b'1//1 2/1/1 3//1', b'1/1 2//1 3']:
            with self.subTest(first=first):
                result, r = self.audit(QUAD + attrs + b'f ' + first + b'\nf 1 3 4\n', '--allow-boundary')
                self.assertEqual(result.returncode, 2)
                self.assertEqual(list(r['faces']), ['2'])
                self.assertIn('角格式', r['diagnostics'][0]['message'])

    def test_uniform_valid_corner_forms_can_change_between_faces(self):
        for fields in [b'1 2 3', b'1/1 2/1 3/1', b'1//1 2//1 3//1',
                       b'1/1/1 2/1/1 3/1/1']:
            with self.subTest(fields=fields):
                result, r = self.audit(QUAD + b'vt 0 0\nvn 0 0 1\nf ' + fields + b'\nf 1 3 4\n', '--allow-boundary')
                self.assertEqual(result.returncode, 0)
                self.assertEqual(len(r['faces']), 2)

    def test_real_export_repaired_from_reopened_report(self):
        data = (ROOT / 'examples' / 'collar.obj').read_bytes().splitlines()
        target = [i for i, line in enumerate(data) if line.startswith(b'f ')][15]
        original_line = data[target]
        data[target] = b'f ' + b' '.join(original_line.split()[1:][::-1])
        result, r = self.audit(b'\n'.join(data), '--allow-boundary')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(r['summary']['same_direction'], 4)
        component, = r['orientation']['components']
        self.assertEqual(component['flip_faces'], [16])
        for face in component['flip_faces']:
            row = r['faces'][str(face)]['lines'][0] - 1
            data[row] = b'f ' + b' '.join(data[row].split()[1:][::-1])
        self.assertEqual(data[target], original_line)
        result, r = self.audit(b'\n'.join(data), '--allow-boundary')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(r['summary']['same_direction'], 0)
        self.assertEqual(r['summary']['boundary'], 24)

    def test_mobius_cycle_in_json_and_terminal(self):
        result, r = self.audit((ROOT / 'examples' / 'mobius.obj').read_bytes(), '--allow-boundary')
        self.assertEqual(result.returncode, 1)
        component, = r['orientation']['components']
        self.assertIsNone(component['flip_faces'])
        self.assertEqual(len(component['conflict_cycle']['edges']), 6)
        self.assertIn('方向矛盾环', result.stdout)
