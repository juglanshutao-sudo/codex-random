import json
import subprocess
import sys
import unittest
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

if __name__ == '__main__':
    unittest.main()
