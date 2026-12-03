import json
import subprocess
import sys
import unittest
import re
from xml.etree import ElementTree as ET
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "tower.py"

def cli(*args):
    return subprocess.run([sys.executable, str(CLI), *map(str,args)],
                          capture_output=True, text=True)

class MethodTests(unittest.TestCase):
    def score(self, stage, pn, *options):
        p = cli(stage, pn, *options, "--format", 'json')
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_plain_bob_course(self):
        data = self.score(6, 'x16x16x16,12')
        self.assertEqual(data['rows'][::12], ['123456','135264','156342','164523','142635','123456'])
        self.assertEqual(len(data['rows']), 61)
        self.assertIsNone(data['first_repeat'])
        self.assertEqual(data['expanded'], ['x', '16'] * 5 + ['x', '12'])

    def test_false_witness(self):
        data = self.score(4,'xx14','--leads',1)
        self.assertEqual(data['first_repeat'], {'row':'1234','first':0,'again':2})

    def test_right_hand_mirror(self):
        self.assertEqual(len(self.score(5,'3,1.5.1.5.1','--leads',1)['expanded']),10)

    def test_inferred_outer_places(self):
        self.assertEqual(self.score(7,'4','--leads',1)['expanded'],['147'])

    def test_bad_notation(self):
        for stage, pn in [(5,'x'),(6,'13'),(6,'11'),(6,'x..12'),(6,'x,'),(6,'7')]:
            with self.subTest(pn=pn):
                p = cli(stage,pn)
                self.assertEqual(p.returncode,2)
                self.assertEqual(p.stdout,'')

    def test_print_carries_track(self):
        p = cli(6,'x16x16x16,12','--format','html','--bell',3)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn('<svg',p.stdout)
        self.assertIn('Bell 3',p.stdout)

    def test_twelve_place_print_column(self):
        pn = '1234567890ET'
        result = cli(12,pn,'--leads',1,'--format','html')
        svg = ET.fromstring(re.search(r'<svg.*?</svg>',result.stdout,re.S).group())
        text = svg.findall('text')
        cell = next(t for t in text if t.text == pn)
        anchor = float(cell.get('x'))
        left = anchor - (7 * len(pn) if cell.get('text-anchor') == 'end' else 0)
        self.assertLessEqual(left + 7 * len(pn),300)
        last_bell = max(float(t.get('x')) for t in text if t.get('class') in ['num','active'])
        self.assertGreater(left-last_bell,5)

    def test_called_touch(self):
        calls = ['--leads',6,'--call','2:14','--call','3:1234','--call','5:14','--call','6:1234']
        score = self.score(6,'x16x16x16,12',*calls)
        self.assertEqual(len(score['rows']),73)
        self.assertTrue(score['closed'])
        self.assertIsNone(score['first_repeat'])
        self.assertEqual(score['calls'], {'2':'14','3':'1234','5':'14','6':'1234'})
        q = cli(6,'x16x16x16,12',*calls)
        row24 = next(line for line in q.stdout.splitlines() if line.strip().split()[:1] == ['24'])
        self.assertEqual(row24.split()[2], '14')
        html = cli(6,'x16x16x16,12',*calls,'--format','html').stdout
        self.assertIn('Call 1234',html)
        self.assertIn('place bell',html)

    def test_bad_call(self):
        for extra in [['--call','1:14'],['--leads','3','--call','4:14'],
                      ['--leads','1','--call','1:x14'],['--leads','1','--call','1:13'],
                      ['--leads','2','--call','2:14','--call','2:12']]:
            with self.subTest(args=extra):
                self.assertEqual(cli(6,'x',*extra).returncode,2)

if __name__ == '__main__':
    unittest.main()
