import gzip
import tempfile
import unittest
from pathlib import Path

import numpy as np

from area import Case, METHODS, disk_lattice_variance, sample, study_cases, summarize
from run import load_run, write_run


class Geometry(unittest.TestCase):
    def test_half_open_edges(self):
        case = Case(16, 'rect', 0.5, 0.25)
        xy = np.array([[0.25,0.375], [0.75,0.5], [0.5,0.625], [0.25,0.5]])
        np.testing.assert_array_equal(case.contains(xy), [True, False, False, True])
        self.assertEqual(Case(1, 'rect', 1, 1, 90).cs, (0, 1))

    def test_invalid_dimensions(self):
        for args in [(1,'rect',1,1,45), (0,'rect',1,1,0), (1,'disk',1,0.5,0),
                     (1,'disk',-1,-1,0), (1,'rect',float('nan'),1,0)]:
            with self.assertRaises(ValueError):
                Case(*args)

    def test_exact_cell_counts(self):
        for method in METHODS:
            hits = sample(Case(8,'rect',1,1), method, 17, 0)
            np.testing.assert_array_equal(hits, 64)
        np.testing.assert_array_equal(sample(Case(16,'rect',0.5,0.25), 'lattice', 300, 5), 32)

    def test_small_circle(self):
        # Diameter smaller than spacing => lattice hit count is Bernoulli.
        case = Case(4,'disk',0.2,0.2)
        p = 16*case.area
        self.assertAlmostEqual(disk_lattice_variance(case), p*(1-p)/256)


class Archive(unittest.TestCase):
    def test_roundtrip_and_seed(self):
        case = study_cases()[0]
        with tempfile.TemporaryDirectory() as tmp:
            start = Path(tmp)/'start'
            write_run(start, [case], 64, 22)
            saved = load_run(start)[0]
            self.assertEqual(saved[0], case)
            for method in METHODS:
                np.testing.assert_array_equal(saved[1][method], sample(case, method, 64, 22))
            with self.assertRaisesRegex(ValueError, 'already exists'):
                write_run(start, [case], 64, 22)
            with gzip.open(start/'hits.csv.gz','wt') as f:
                f.write('case,trial,iid,lattice,stratified\n0,1,0,0,0\n')
            with self.assertRaisesRegex(ValueError, 'order'):
                load_run(start)

    def test_zero_variance(self):
        case = Case(1, 'rect', 1, 1)
        rows = summarize(case, {k:np.ones(16, dtype=int) for k in METHODS})
        self.assertTrue(all(r['ratio'] is None and r['rmse'] == 0 for r in rows))


if __name__ == '__main__':
    unittest.main()
