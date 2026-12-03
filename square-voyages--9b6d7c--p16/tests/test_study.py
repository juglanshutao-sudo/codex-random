"""Independent expected first-return periods for the six teaching examples."""
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from study import flights
from certificate import verify


class Study(unittest.TestCase):
    def test_six_teaching_examples(self):
        samples=flights()
        for speed, group in enumerate(samples,1):
            for i, cert in enumerate(group):
                verify(cert['input'],cert)
                self.assertEqual(cert['components'][0]['genus'],2)
                self.assertEqual(cert['time'],str([F(2),F(1,2),F(1)][i]/speed))
                self.assertEqual(cert['word'],[['R','U'],[],['U','R']][i])
                self.assertEqual(cert['orbit'],[[2,1],None,[2]][i])
                if i==1:
                    self.assertEqual(cert['vertex'],{'sheet':2,'corner':'NE','class':1})
                    self.assertEqual(cert['vertices'][0]['angle_turns'],3)
                    self.assertIsNone(cert['unit_permutation'])
                else:
                    self.assertEqual(cert['unit_permutation'],[[2,1,3],None,[3,2,1]][i])

if __name__=='__main__':
    unittest.main(verbosity=2)
