import itertools
import subprocess
import sys
import unittest
from alignment import Alignment

class Certainty(unittest.TestCase):
    def test_against_every_witness(self):
        for a in itertools.product('ab',repeat=3):
            for b in itertools.product('ab',repeat=4):
                m=Alignment(a,b)
                visits=[0]*len(a); punches=[0]*len(b)
                for k in range(1,m.count+1):
                    for i,j in m.witness(k):
                        visits[i]+=1; punches[j]+=1
                self.assertEqual(m.participation(),(visits,punches))
    def test_empty_filter(self):
        for args in [['--run',''],['--run','DOUBLE','--route','']]:
            p=subprocess.run([sys.executable,'verdict.py','examples/event.json','examples/punches.csv',*args],capture_output=True)
            self.assertEqual(p.returncode,2)
