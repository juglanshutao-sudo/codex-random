import unittest
from relaxation import suffix_bound

class RelaxationRisk(unittest.TestCase):
    def test_skill_capacity_and_duplicate_promise(self):
        bound, conflict = suffix_bound([('x',1,{'A','B'},'A'),('y',1,{'A','B'},'A'),
                                        ('z',2,{'A'},'A')], {'A':0,'B':0,'C':0}, 0)
        self.assertIsNone(conflict)
        self.assertEqual(bound,(1,5))

    def test_daily_capacity_witness(self):
        rows=[(str(i),1,{'A','B'},None) for i in range(3)]
        bound,conflict=suffix_bound(rows,{'A':0,'B':0},0)
        self.assertIsNone(bound)
        self.assertEqual(conflict['kind'],'daily_capacity')
        self.assertEqual(conflict['seats'],['0','1','2'])
        self.assertEqual(conflict['candidates'],['A','B'])

    def test_exhaustive_prefix_matrix(self):
        from experiments.validate_bounds import run
        summary=run()
        self.assertEqual(summary['cases'],101)
        self.assertGreater(summary['impossible_detected'],0)
        self.assertGreater(summary['impossible_undetected'],0)
