"""Known answers and an independent exhaustive oracle, written before rebuilt core."""
import itertools
import unittest
from plate_layout.core import normalize_spec, diagnose, solve

def tiny(rows=2, cols=2):
    return {"schema_version":1,"name":"V0","plate":{"rows":rows,"columns":cols},
            "samples":[{"sample_id":"a","treatment":"A","biological_replicate":"1","technical_replicates":2},
                       {"sample_id":"b","treatment":"B","biological_replicate":"1","technical_replicates":2}],
            "weights":{"row":1,"column":1,"adjacent_treatment":0,"adjacent_biological":0}}

class SemanticProbe(unittest.TestCase):
    def test_known_confounding(self):
        d=diagnose(normalize_spec(tiny()),[0,1,2,3])
        self.assertAlmostEqual(d['row_association']['cramers_v'],1)
        self.assertAlmostEqual(d['column_association']['cramers_v'],0)
        self.assertAlmostEqual(d['row_loss'],1)
        self.assertAlmostEqual(d['column_loss'],0)
    def test_checkerboard_is_zero(self):
        d=diagnose(normalize_spec(tiny()),[0,2,3,1])
        self.assertAlmostEqual(d['objective'],0)
        self.assertEqual(d['adjacent_treatment_pairs'],0)
        self.assertAlmostEqual(d['row_association']['cramers_v'],0)
    def test_sparse_degenerate_axis_is_not_false_zero(self):
        d=diagnose(normalize_spec(tiny(2,4)),[0,1,2,3,-1,-1,-1,-1])
        self.assertAlmostEqual(d['row_loss'],1)
        self.assertIsNone(d['row_association']['cramers_v'])
    def test_exact_solver_against_independent_enumeration(self):
        def oracle(pos):
            total=0
            for group in ([0,1],[2,3]):
                total+=sum((sum(pos[u]//3==r for u in group)-1)**2 for r in range(2))
                total+=sum((sum(pos[u]%3==c for u in group)-2/3)**2 for c in range(3))
            return total/4
        expected=min(oracle(pos) for pos in itertools.permutations(range(6),4))
        result=solve(normalize_spec(tiny(2,3)),seed=17,candidates=2,iterations=200)
        self.assertEqual(result['method'],'exact')
        self.assertAlmostEqual(result['metrics']['objective'],expected)
        self.assertAlmostEqual(expected,1/3)

if __name__=='__main__':unittest.main()
