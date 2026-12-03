import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Cli(unittest.TestCase):
    def invoke(self, csv_text, mapping=None, fmt='--json'):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / 'district.csv'
            path.write_text(csv_text, encoding='utf-8')
            args = [sys.executable, '-B', str(ROOT/'margin_witness.py'), str(path)]
            if fmt:
                args.append(fmt)
            if mapping is not None:
                group = Path(tmp) / 'group.csv'
                group.write_text(mapping, encoding='utf-8')
                args += ['--merge', str(group)]
            return subprocess.run(args, capture_output=True, text=True)

    def test_brief(self):
        src = (ROOT/'examples/two_districts.csv').read_text()
        out = self.invoke(src)
        self.assertEqual(out.returncode, 0)
        r = json.loads(out.stdout)
        self.assertEqual(r['fine']['contrast']['lower'], '-1/5')
        self.assertEqual(r['fine']['contrast']['upper'], '3/5')
        self.assertEqual(r['fine']['regression'], dict(slope='1/3',intercept='1/3',
                                                       inside_bounds=True,attainable=False))
        self.assertIn('lower witness', self.invoke(src, fmt=None).stdout)

    def test_integer_skip_zero(self):
        r=json.loads(self.invoke('district,N,A,Y\nx,3,1,1\n').stdout)
        self.assertEqual(r['fine']['contrast']['signs'], ['negative','positive'])

    def test_absent_groups(self):
        for a,reason in [(0,'empty_A'),(6,'empty_B')]:
            r=json.loads(self.invoke(f'district,N,A,Y\nx,6,{a},2\n').stdout)
            self.assertEqual(r['fine']['contrast'], dict(defined=False, reason=reason))
            self.assertIsNone(r['width_increase'])

    def test_totals_use_person_weights(self):
        # Point identification here: everyone in district S participates, no one in T does.
        # Within both districts the A-B gap is zero. Nationally A is concentrated in S.
        r=json.loads(self.invoke('district,N,A,Y\nS,10,8,10\nT,30,3,0\n').stdout)
        self.assertEqual(r['fine']['contrast']['lower'], '210/319')
        self.assertEqual(r['fine']['contrast']['count'], 1)

    def test_maps_and_utf8(self):
        margins='\ufeffY,A,N,district\n1,1,2,"甲,乙"\n2,2,2,丙\n'
        mapping='group,district\n一,"甲,乙"\n二,丙\n'
        r=json.loads(self.invoke(margins,mapping).stdout)
        self.assertEqual(r['width_increase'],'0')
        self.assertEqual(r['fine']['contrast'],r['released']['contrast'])

    def test_large_integers(self):
        n = 10**30
        r=json.loads(self.invoke(f'district,N,A,Y\nx,{n},{n//2},{n//2}\n').stdout)
        self.assertEqual(r['fine']['contrast']['count'],n//2+1)
        self.assertEqual(r['fine']['contrast']['lower'],'-1')

    def test_invalid_input(self):
        for bad in ['district,N,A,Y\n','district,N,A,A\n1,2,3,4\n',
                    'district,N,A,Y\nx,6,7,2\n','district,N,A,Y\nx,0,0,0\n',
                    'district,N,A,Y\nx,1,1,0\nx,1,0,0\n','district,N,A,Y\nx,1.1,1,0\n',
                    'district,N,A,Y\nx,1,0,0,2\n','district,N,A,Y\nx,1,0\n']:
            with self.subTest(src=bad):
                r=self.invoke(bad)
                self.assertEqual(r.returncode,2)
                self.assertIn('input error:',r.stderr)
                self.assertEqual(r.stdout,'')

    def test_invalid_map(self):
        src=(ROOT/'examples/two_districts.csv').read_text()
        for rows in ['West,one\n', 'West,g\nEast,g\nExtra,g\n','West,g\nWest,h\nEast,h\n']:
            self.assertEqual(self.invoke(src,'district,group\n'+rows).returncode,2)


if __name__=='__main__':
    unittest.main(verbosity=2)
