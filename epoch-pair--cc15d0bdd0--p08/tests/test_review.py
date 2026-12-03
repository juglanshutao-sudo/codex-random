from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
import subprocess
import sys

from test_archive import A, B, C, D, E, F, ROOT, changed


class ReviewCases(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=ROOT / 'tests')
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/'archive.tle'

    def invoke(self, lines, fmt, stamp='2004-02-01T00:00:00Z'):
        self.path.write_bytes(('\r\n'.join(lines)+'\r\n').encode())
        return subprocess.run([sys.executable, '-B', str(ROOT/'epoch_pair.py'), str(self.path),
                               '--as-of', stamp, '--format', fmt], capture_output=True, check=True)

    def test_damaged_labels_stay_local(self):
        for label in ['0 ABC\x00DEF', '0 '+'A'*25, '0 café', '0 ']:
            with self.subTest(label=label):
                report=json.loads(self.invoke([label,A,B,'0 VANGUARD',A,B],'json').stdout)
                self.assertEqual(report['selected'],1)
                self.assertEqual([(d['code'],d['lines']) for d in report['rejected']], [('invalid-name',[1])])

    def test_mixed_export_conflict_and_future(self):
        alt=changed(B,43,51,' 19.3265')
        rows=[A,B,A,alt,C,D,C,D,E,F]
        r=self.invoke(rows, 'tle')
        self.assertEqual(r.stdout.decode().splitlines(),[C,D])
        self.assertIn('conflict: 00005',r.stderr.decode())
        self.assertIn('future only: 06251',r.stderr.decode())
        self.assertNotIn('04632',r.stderr.decode())
        reloaded=json.loads(self.invoke(r.stdout.decode().splitlines(),'json').stdout)
        self.assertEqual(reloaded['selected'],1)
        self.assertEqual(reloaded['rejected'],[])

    def test_decisions_bind_exact_bytes_and_conflicting_columns(self):
        import hashlib
        alt_b = changed(B,43,51,' 19.3265')
        rows = [A,B,A,B,A,alt_b,C,D,E,F]
        report = json.loads(self.invoke(rows, 'json').stdout)
        src = self.path.read_bytes()
        self.assertIn({'file':str(self.path), 'bytes':len(src), 'sha256':hashlib.sha256(src).hexdigest()},
                      report['sources'])
        conflict = report['objects']['00005']['conflict_fields']
        self.assertEqual([(r['element_line'],r['columns'],r['field']) for r in conflict],
                         [(2,[44,51],'mean anomaly')])
        self.assertEqual([(v['raw'], [s['line'] for s in v['sources']]) for v in conflict[0]['values']],
                         [(' 19.3264',[2,4]),(' 19.3265',[6])])
        self.assertEqual(report['objects']['04632']['selected_source']['lines'],[7,8])
        self.assertEqual(report['objects']['06251']['first_future_epoch'],'2006-06-25T19:46:43.980096Z')
        self.path.write_bytes(src.replace(b'\r\n',b'\n'))
        reread = json.loads(subprocess.check_output([sys.executable,'-B',str(ROOT/'epoch_pair.py'),
                          str(self.path),'--as-of','2004-02-01T00:00:00Z']))
        self.assertNotEqual(report['sources'][0]['sha256'], reread['sources'][0]['sha256'])
        self.assertEqual(report['objects'], reread['objects'])
