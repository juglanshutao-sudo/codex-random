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
                       b'f -4/-2/-1 -3/2/1 \\\n -2//1 -1 # quad\nv 8 8 8\n')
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
