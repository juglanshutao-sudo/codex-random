import csv
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from firn import ICE, Year, read_history, sample, simulate

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'examples/drift-ridge.csv'
HEADER = 'year,accumulation_m_we,fresh_density_kg_m3,k_per_year'


class PhysicalModel(unittest.TestCase):
    def test_known_single_layer(self):
        budgets, layers = simulate([Year(1, .25, 250, math.log(2))])
        solid = 250 / ICE
        h = solid + (1 - solid) / 2
        self.assertAlmostEqual(budgets[0].end_depth_m, h)
        self.assertAlmostEqual(layers[0].density_kg_m3, 250/h)
        self.assertAlmostEqual(budgets[0].shortening_m, (1-solid)/2)
        self.assertAlmostEqual(layers[0].base_m, h)

    def test_constant_forcing_geometric_sum(self):
        for n in (1, 20, 300):
            for k in (0., 1e-10, .05, 10., 1000.):
                rows = [Year(i, .25, 250., k) for i in range(n)]
                budgets, layers = simulate(rows)
                q = math.exp(-k)
                powers = n if k == 0 else q * math.expm1(-n*k) / math.expm1(-k)
                expected = n*250/ICE + (1 - 250/ICE)*powers
                self.assertAlmostEqual(budgets[-1].end_depth_m, expected, places=9)
                self.assertAlmostEqual(layers[-1].base_m, expected, places=9)

    def test_annual_budget_and_full_sample(self):
        history = read_history(EXAMPLE)
        budgets, layers = simulate(history)
        previous_depth = previous_mass = 0.
        for r, b in zip(history, budgets):
            self.assertAlmostEqual(previous_depth + r.fresh_height - b.shortening_m, b.end_depth_m)
            self.assertAlmostEqual(previous_mass + r.mass, b.column_mass_kg_m2)
            self.assertGreaterEqual(b.shortening_m, 0)
            previous_depth, previous_mass = b.end_depth_m, b.column_mass_kg_m2
        for l in layers:
            self.assertAlmostEqual((l.base_m-l.top_m)*l.density_kg_m3, l.mass_kg_m2)
        parts = sample(layers, 0, layers[-1].base_m)
        self.assertAlmostEqual(sum(p.mass_kg_m2 for p in parts), previous_mass)
        self.assertEqual(len(parts), len(layers))

    def test_hiatus_at_both_ends_and_middle(self):
        history = [Year(i, a, 500, 0) for i,a in enumerate([0, .5, 0, .5, 0])]
        _, layers = simulate(history)
        self.assertEqual([(l.age_top_yr,l.age_base_yr) for l in layers], [(1,2),(3,4)])
        cut = sample(layers,.5,1.25)
        self.assertEqual([(p.age_top_yr,p.age_base_yr,p.mass_kg_m2) for p in cut],
                         [(1.5,2.,250.),(3.,3.25,125.)])
        self.assertEqual([p.year for p in sample(layers, 1.,2.)], [1])
        for limits in ((0,0),(-1,1),(0,2.1),(1,0),(math.nan,1),(0,math.inf)):
            with self.assertRaises(ValueError):
                sample(layers,*limits)

    def test_dense_snow_retains_weight_and_depth(self):
        budgets, _ = simulate([Year(1, .917, 917, 40), Year(2, 0, 400, .2)])
        self.assertEqual([b.end_depth_m for b in budgets], [1,1])
        self.assertEqual([b.shortening_m for b in budgets], [0,0])


class InputAndCommand(unittest.TestCase):
    def test_bad_csvs(self):
        cases = ['1,0,320,.02', '1,nan,320,.02', '1,.2,320,inf', '1,.2,1000,.02',
                 '1,.2,0,.02','1,-.2,320,.02','1,.2,320,-.1','1,.2,320',
                 '1,.2,320,.1,400','1,.2,320,.1\n3,.2,320,.1',
                 '1,.2,320,.1\n1,.2,320,.1']
        with TemporaryDirectory() as d:
            path = Path(d)/'sample.csv'
            for case in cases:
                with self.subTest(case=case):
                    path.write_text(HEADER+'\n'+case+'\n')
                    with self.assertRaises(ValueError):
                        read_history(path)

    def test_cli_products_and_failure_atomicity(self):
        with TemporaryDirectory() as d:
            output = Path(d)/'result'
            cmd = [sys.executable,str(ROOT/'core.py'),'run',str(EXAMPLE),'--out',str(output)]
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertEqual(sorted(p.name for p in output.iterdir()),
                             ['age-depth.csv','annual-budget.csv','profile.svg'])
            with (output/'age-depth.csv').open() as f:
                log = list(csv.DictReader(f))
            res = subprocess.run([sys.executable,str(ROOT/'core.py'),'sample',str(EXAMPLE),
                                  log[1]['top_m'],log[1]['base_m']],check=True,
                                 capture_output=True,text=True)
            sample_rows = list(csv.DictReader(res.stdout.splitlines()))
            self.assertEqual(len(sample_rows),1)
            self.assertEqual(sample_rows[0]['mass_kg_m2'],log[1]['mass_kg_m2'])
            original = (output/'age-depth.csv').read_bytes()
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual((output/'age-depth.csv').read_bytes(),original)


if __name__ == '__main__':
    unittest.main()
