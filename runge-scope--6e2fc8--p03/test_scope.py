import csv
import gzip
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from interpolation import FUNCTIONS, decimal_reference, dot, make_basis, nodes

HERE = Path(__file__).resolve().parent


class InterpolationTests(unittest.TestCase):
    def test_nodes_and_affine_reproduction(self):
        for layout in ('uniform','lobatto'):
            xs = nodes(layout,15)
            for method in ('fh','polynomial','linear'):
                basis = make_basis(xs,method)
                ys = [2*x+0.5 for x in xs]
                for i,x in enumerate(xs):
                    self.assertEqual(dot(basis(x),ys),ys[i])
                for q in (-.998,.013,.7):
                    self.assertAlmostEqual(dot(basis(q),ys),2*q+.5,places=11)

    def test_degree_and_decimal_agreement(self):
        xs = nodes('lobatto',12)
        for d in (0,1,3,11):
            ys = list(map(FUNCTIONS['wave'],xs))
            basis = make_basis(xs,'fh',d)
            for q in (-.961,-.13,.83):
                self.assertAlmostEqual(dot(basis(q),ys),float(decimal_reference(xs,ys,q,'fh',d)),places=12)
                powers = [x**d for x in xs]
                self.assertAlmostEqual(dot(basis(q),powers),q**d,places=12)

    def test_aligned_cusp_and_norm_witness(self):
        xs = nodes('uniform',17)
        for method in ('fh','polynomial','linear'):
            row = make_basis(xs,method)(.953)
            signs = [math.copysign(1,b) for b in row]
            self.assertAlmostEqual(float(decimal_reference(xs,signs,.953,method)),sum(map(abs,row)),places=10)
        ys = list(map(abs,xs))
        self.assertAlmostEqual(dot(make_basis(xs,'linear')(.055),ys),.055)
        self.assertGreater(abs(dot(make_basis(xs,'fh')(.055),ys)-.055),1e-3)

    def test_neighbors_and_invalid_inputs(self):
        xs = nodes('uniform',9)
        for method in ('fh','linear','polynomial'):
            for q in (math.nextafter(0.,1.),math.nextafter(1.,0.)):
                self.assertAlmostEqual(sum(make_basis(xs,method)(q)),1.)
            with self.assertRaises(ValueError):
                make_basis([0.,0.],method)
            with self.assertRaises(ValueError):
                make_basis(xs,method)(2.)

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'results'
            cmd = [sys.executable,str(HERE/'runge_scope.py'),'--nodes','9','--layouts','uniform',
                   '--functions','cusp','--noise','0','--grid','101','--out',str(out)]
            subprocess.run(cmd,check=True,capture_output=True)
            with gzip.open(out/'profiles.csv.gz','rt') as f:
                self.assertEqual(len(list(csv.DictReader(f))),303)
            with (out/'noise.csv').open() as f:
                self.assertTrue(all(r['edge_gain']=='' and float(r['input_norm'])==0 for r in csv.DictReader(f)))
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)


if __name__ == '__main__':
    unittest.main()
